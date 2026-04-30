"""Admin panel router — /admin"""
import json
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from app.database import get_db
from app.auth import generate_token, verify_token
from app.config import UPLOAD_DIR

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("")
async def admin_page():
    """Serve the admin panel HTML."""
    return HTMLResponse(content=ADMIN_HTML)


@router.post("/login")
async def admin_login(request: Request):
    """Admin login endpoint."""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"success": False, "message": "Invalid request"}, status_code=400)

    username = body.get("username", "")
    password = body.get("password", "")
    token = generate_token(username, password)

    if token:
        resp = JSONResponse({"success": True, "token": token, "message": "登录成功"})
        resp.set_cookie("admin_token", token, httponly=True, max_age=86400)
        return resp
    return JSONResponse({"success": False, "message": "用户名或密码错误"}, status_code=401)


@router.get("/verify")
async def verify_auth(request: Request):
    """Verify admin session token."""
    token = request.cookies.get("admin_token", "")
    if verify_token(token):
        return JSONResponse({"valid": True})
    return JSONResponse({"valid": False}, status_code=401)


@router.get("/contacts")
async def list_contacts(
    request: Request,
    status: str = "",
    type: str = "",
    urgency: str = "",
    tag: str = "",
    search: str = "",
    page: int = 1,
    per_page: int = 20,
):
    """List contacts with filtering."""
    token = request.cookies.get("admin_token", "")
    if not verify_token(token):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    db = await get_db()

    where_clauses = []
    params = []

    if status:
        where_clauses.append("status = ?")
        params.append(status)
    if type:
        where_clauses.append("type = ?")
        params.append(type)
    if urgency:
        where_clauses.append("urgency = ?")
        params.append(urgency)
    if search:
        where_clauses.append("(name LIKE ? OR email LIKE ? OR message LIKE ? OR org_name LIKE ?)")
        search_pat = f"%{search}%"
        params.extend([search_pat, search_pat, search_pat, search_pat])

    where_sql = ""
    if where_clauses:
        where_sql = "WHERE " + " AND ".join(where_clauses)

    # Count total
    count_row = await db.execute(f"SELECT COUNT(*) FROM contacts {where_sql}", params)
    total = (await count_row.fetchone())[0]

    # Fetch page
    offset = (page - 1) * per_page
    rows = await db.execute(
        f"SELECT * FROM contacts {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        params + [per_page, offset],
    )
    columns = [d[0] for d in rows.description]
    results = []
    for row in await rows.fetchall():
        record = dict(zip(columns, row))
        record["attachments"] = json.loads(record.get("attachments", "[]"))
        record["tags"] = json.loads(record.get("tags", "[]"))
        results.append(record)

    return JSONResponse({
        "contacts": results,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
    })


@router.get("/contacts/{contact_id}")
async def get_contact(request: Request, contact_id: int):
    """Get a single contact record."""
    token = request.cookies.get("admin_token", "")
    if not verify_token(token):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    db = await get_db()
    row = await db.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
    columns = [d[0] for d in row.description]
    row_data = await row.fetchone()
    if not row_data:
        return JSONResponse({"error": "Not found"}, status_code=404)

    record = dict(zip(columns, row_data))
    record["attachments"] = json.loads(record.get("attachments", "[]"))
    record["tags"] = json.loads(record.get("tags", "[]"))
    return JSONResponse(record)


@router.patch("/contacts/{contact_id}")
async def update_contact(request: Request, contact_id: int):
    """Update contact status/tags."""
    token = request.cookies.get("admin_token", "")
    if not verify_token(token):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)

    db = await get_db()

    updates = []
    params = []

    if "status" in body:
        valid_statuses = ("new", "contacted", "in_progress", "resolved", "archived")
        if body["status"] not in valid_statuses:
            return JSONResponse({"error": f"Invalid status. Must be one of: {valid_statuses}"}, status_code=400)
        updates.append("status = ?")
        params.append(body["status"])

    if "tags" in body:
        updates.append("tags = ?")
        params.append(json.dumps(body["tags"]))

    if "message" in body:
        updates.append("message = ?")
        params.append(body["message"])

    if not updates:
        return JSONResponse({"error": "No fields to update"}, status_code=400)

    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(contact_id)

    await db.execute(
        f"UPDATE contacts SET {', '.join(updates)} WHERE id = ?",
        params,
    )
    await db.commit()

    return JSONResponse({"success": True, "message": "更新成功"})


@router.delete("/contacts/{contact_id}")
async def delete_contact(request: Request, contact_id: int):
    """Delete a contact record."""
    token = request.cookies.get("admin_token", "")
    if not verify_token(token):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    db = await get_db()
    await db.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    await db.commit()
    return JSONResponse({"success": True, "message": "已删除"})


# ============================================================================
# Admin Panel HTML Template
# ============================================================================
ADMIN_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>晋宜斋 — 管理面板</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#f5f5f5;color:#333}
.container{max-width:1200px;margin:0 auto;padding:20px}
h1{margin-bottom:20px;font-size:1.5rem}
.card{background:#fff;border-radius:8px;padding:20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.1)}

/* Login */
#login-screen{max-width:400px;margin:80px auto}
#login-screen input{width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:4px;font-size:1rem}
#login-screen button{width:100%;padding:12px;background:#4a90d9;color:#fff;border:none;border-radius:4px;font-size:1rem;cursor:pointer}
#login-screen button:hover{background:#357abd}

/* Filters */
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}
.filters select,.filters input{padding:8px;border:1px solid #ddd;border-radius:4px;font-size:.9rem}
.filters input[type="text"]{flex:1;min-width:150px}
.filters button{padding:8px 16px;background:#4a90d9;color:#fff;border:none;border-radius:4px;cursor:pointer}

/* Table */
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{padding:10px 8px;text-align:left;border-bottom:1px solid #eee}
th{background:#f9f9f9;font-weight:600}
tr:hover{background:#f0f7ff}
tr{cursor:pointer}

/* Badges */
.badge{display:inline-block;padding:2px 8px;border-radius:12px;font-size:.75rem;font-weight:600}
.badge-new{background:#e3f2fd;color:#1565c0}
.badge-contacted{background:#fff3e0;color:#e65100}
.badge-in_progress{background:#f3e5f5;color:#6a1b9a}
.badge-resolved{background:#e8f5e9;color:#2e7d32}
.badge-archived{background:#eceff1;color:#546e7a}
.urgency-urgent{color:#d32f2f;font-weight:700}
.urgency-high{color:#f57c00}
.urgency-normal{color:#1976d2}
.urgency-low{color:#388e3c}

.tag{display:inline-block;padding:1px 6px;background:#e0e0e0;border-radius:8px;font-size:.7rem;margin:1px}

/* Modal */
.modal-overlay{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.4);z-index:100}
.modal{display:none;position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);background:#fff;border-radius:12px;padding:24px;width:90%;max-width:600px;max-height:80vh;overflow-y:auto;z-index:101;box-shadow:0 4px 20px rgba(0,0,0,.2)}
.modal h2{margin-bottom:16px}
.modal .field{margin-bottom:12px}
.modal .field label{font-weight:600;display:block;margin-bottom:4px;font-size:.85rem;color:#666}
.modal .field .value{font-size:1rem}
.modal .close{position:absolute;top:12px;right:16px;font-size:1.5rem;cursor:pointer;color:#999}
.modal .actions{display:flex;gap:8px;margin-top:16px}
.modal .actions button{padding:8px 16px;border:none;border-radius:4px;cursor:pointer;font-size:.9rem}
.btn-primary{background:#4a90d9;color:#fff}
.btn-danger{background:#d32f2f;color:#fff}
.btn-secondary{background:#e0e0e0;color:#333}

/* Pagination */
.pagination{display:flex;justify-content:center;gap:4px;margin-top:16px}
.pagination button{padding:6px 12px;border:1px solid #ddd;background:#fff;border-radius:4px;cursor:pointer}
.pagination button.active{background:#4a90d9;color:#fff;border-color:#4a90d9}

/* Add tag input */
.tag-input-row{display:flex;gap:8px;margin-top:8px}
.tag-input-row input{flex:1;padding:6px;border:1px solid #ddd;border-radius:4px}
.tag-input-row button{padding:6px 12px;background:#4a90d9;color:#fff;border:none;border-radius:4px;cursor:pointer}

/* Toast */
.toast{position:fixed;top:20px;right:20px;padding:12px 20px;background:#333;color:#fff;border-radius:8px;z-index:200;display:none;animation:fadeIn .3s}
@keyframes fadeIn{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:translateY(0)}}
</style>
</head>
<body>

<!-- Login Screen -->
<div id="login-screen" class="card">
  <h1 style="text-align:center">🐮 晋宜斋管理面板</h1>
  <input type="text" id="username" placeholder="用户名" autocomplete="username">
  <input type="password" id="password" placeholder="密码" autocomplete="current-password">
  <button onclick="doLogin()">登录</button>
  <p id="login-error" style="color:red;text-align:center;margin-top:8px;display:none"></p>
</div>

<!-- Main Panel (hidden until login) -->
<div id="main-panel" style="display:none">
<div class="container">
  <h1>🐮 晋宜斋 — 联络管理</h1>

  <div class="card">
    <div class="filters">
      <select id="filter-status" onchange="loadContacts()">
        <option value="">全部状态</option>
        <option value="new">🆕 新联络</option>
        <option value="contacted">📞 已联系</option>
        <option value="in_progress">🔄 进行中</option>
        <option value="resolved">✅ 已解决</option>
        <option value="archived">📦 已归档</option>
      </select>
      <select id="filter-type" onchange="loadContacts()">
        <option value="">全部类型</option>
        <option value="general">一般</option>
        <option value="business">商务</option>
        <option value="complaint">投诉</option>
        <option value="praise">表扬</option>
        <option value="inquiry">咨询</option>
        <option value="partnership">合作</option>
        <option value="other">其他</option>
      </select>
      <select id="filter-urgency" onchange="loadContacts()">
        <option value="">全部紧急度</option>
        <option value="urgent">🔴 紧急</option>
        <option value="high">🟠 高</option>
        <option value="normal">🔵 普通</option>
        <option value="low">🟢 低</option>
      </select>
      <input type="text" id="filter-search" placeholder="搜索姓名/邮箱/内容..." onkeyup="debounceSearch()">
      <button onclick="loadContacts()">刷新</button>
    </div>
  </div>

  <div class="card" style="overflow-x:auto">
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>姓名</th>
          <th>邮箱</th>
          <th>组织</th>
          <th>类型</th>
          <th>紧急度</th>
          <th>状态</th>
          <th>标签</th>
          <th>时间</th>
        </tr>
      </thead>
      <tbody id="contacts-table"></tbody>
    </table>
    <div class="pagination" id="pagination"></div>
  </div>
</div>
</div>

<!-- Detail Modal -->
<div class="modal-overlay" id="modal-overlay" onclick="closeModal()"></div>
<div class="modal" id="detail-modal">
  <span class="close" onclick="closeModal()">&times;</span>
  <h2 id="modal-title">联络详情</h2>
  <div id="modal-content"></div>
  <div class="actions" id="modal-actions"></div>
</div>

<!-- Toast -->
<div class="toast" id="toast"></div>

<script>
const API = '/admin';
let currentPage = 1;
let currentContactId = null;
let currentTags = [];
let searchTimeout = null;

// --- Auth ---
async function checkAuth() {
  try {
    const r = await fetch(API + '/verify', {credentials: 'include'});
    if (r.ok) { showPanel(); return; }
  } catch(e) {}
  document.getElementById('login-screen').style.display = 'block';
}

async function doLogin() {
  const u = document.getElementById('username').value;
  const p = document.getElementById('password').value;
  try {
    const r = await fetch(API + '/login', {
      method: 'POST', credentials: 'include',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username: u, password: p})
    });
    const d = await r.json();
    if (d.success) { showPanel(); }
    else {
      const err = document.getElementById('login-error');
      err.textContent = d.message; err.style.display = 'block';
    }
  } catch(e) { showToast('网络错误'); }
}

function showPanel() {
  document.getElementById('login-screen').style.display = 'none';
  document.getElementById('main-panel').style.display = 'block';
  loadContacts();
}

// --- Contacts ---
function debounceSearch() {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(() => { currentPage = 1; loadContacts(); }, 400);
}

async function loadContacts() {
  const status = document.getElementById('filter-status').value;
  const type = document.getElementById('filter-type').value;
  const urgency = document.getElementById('filter-urgency').value;
  const search = document.getElementById('filter-search').value;

  let url = API + '/contacts?page=' + currentPage + '&per_page=20';
  if (status) url += '&status=' + status;
  if (type) url += '&type=' + type;
  if (urgency) url += '&urgency=' + urgency;
  if (search) url += '&search=' + encodeURIComponent(search);

  try {
    const r = await fetch(url, {credentials: 'include'});
    const d = await r.json();
    renderTable(d.contacts);
    renderPagination(d.pages);
  } catch(e) { showToast('加载失败'); }
}

function renderTable(contacts) {
  const tbody = document.getElementById('contacts-table');
  if (!contacts.length) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#999;padding:40px">暂无数据</td></tr>';
    return;
  }
  tbody.innerHTML = contacts.map(c => {
    const tags = (c.tags||[]).map(t => `<span class="tag">${esc(t)}</span>`).join('');
    const statusBadge = `<span class="badge badge-${c.status}">${statusLabel(c.status)}</span>`;
    return `<tr onclick="showDetail(${c.id})">
      <td>#${c.id}</td>
      <td><strong>${esc(c.name)}</strong></td>
      <td>${esc(c.email)}</td>
      <td>${esc(c.org_name||'-')}</td>
      <td>${c.type}</td>
      <td class="urgency-${c.urgency}">${urgencyLabel(c.urgency)}</td>
      <td>${statusBadge}</td>
      <td>${tags}</td>
      <td style="white-space:nowrap">${c.created_at}</td>
    </tr>`;
  }).join('');
}

function renderPagination(pages) {
  const div = document.getElementById('pagination');
  if (pages <= 1) { div.innerHTML = ''; return; }
  let html = '';
  for (let i = 1; i <= pages; i++) {
    html += `<button class="${i===currentPage?'active':''}" onclick="goPage(${i})">${i}</button>`;
  }
  div.innerHTML = html;
}

function goPage(p) { currentPage = p; loadContacts(); }

// --- Detail Modal ---
async function showDetail(id) {
  currentContactId = id;
  try {
    const r = await fetch(API + '/contacts/' + id, {credentials: 'include'});
    const c = await r.json();
    currentTags = c.tags || [];

    document.getElementById('modal-title').textContent = '联络详情 #' + c.id;
    document.getElementById('modal-content').innerHTML = `
      <div class="field"><label>姓名</label><div class="value">${esc(c.name)}</div></div>
      <div class="field"><label>邮箱</label><div class="value">${esc(c.email)}</div></div>
      <div class="field"><label>组织</label><div class="value">${esc(c.org_name||'-')}</div></div>
      <div class="field"><label>电话</label><div class="value">${esc(c.phone||'-')}</div></div>
      <div class="field"><label>类型</label><div class="value">${c.type}</div></div>
      <div class="field"><label>来源</label><div class="value">${c.source}</div></div>
      <div class="field"><label>紧急度</label><div class="value urgency-${c.urgency}">${urgencyLabel(c.urgency)}</div></div>
      <div class="field"><label>内容</label><div class="value" style="white-space:pre-wrap">${esc(c.message||'(无)')}</div></div>
      <div class="field"><label>状态</label><div class="value">${statusSelect(c.status)}</div></div>
      <div class="field"><label>标签</label><div id="tags-display">${currentTags.map(t=>`<span class="tag">${esc(t)} <a href="#" onclick="removeTag('${esc(t)}');return false" style="color:red;text-decoration:none">×</a></span>`).join(' ')}
        <div class="tag-input-row">
          <input id="new-tag-input" placeholder="添加标签...">
          <button onclick="addTag()">添加</button>
        </div>
      </div></div>
      <div class="field"><label>创建时间</label><div class="value">${c.created_at}</div></div>
      <div class="field"><label>更新时间</label><div class="value">${c.updated_at}</div></div>
    `;
    document.getElementById('modal-actions').innerHTML = `
      <button class="btn-primary" onclick="saveChanges()">保存更改</button>
      <button class="btn-danger" onclick="deleteContact()">删除</button>
      <button class="btn-secondary" onclick="closeModal()">关闭</button>
    `;
    document.getElementById('modal-overlay').style.display = 'block';
    document.getElementById('detail-modal').style.display = 'block';
  } catch(e) { showToast('加载详情失败'); }
}

function statusSelect(current) {
  const opts = ['new','contacted','in_progress','resolved','archived'];
  return '<select id="detail-status">' + opts.map(s =>
    `<option value="${s}" ${s===current?'selected':''}>${statusLabel(s)}</option>`
  ).join('') + '</select>';
}

async function saveChanges() {
  const status = document.getElementById('detail-status').value;
  try {
    const r = await fetch(API + '/contacts/' + currentContactId, {
      method: 'PATCH', credentials: 'include',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({status, tags: currentTags})
    });
    const d = await r.json();
    if (d.success) { showToast('保存成功'); closeModal(); loadContacts(); }
    else showToast('保存失败: ' + (d.error||''));
  } catch(e) { showToast('网络错误'); }
}

async function deleteContact() {
  if (!confirm('确定要删除此联络记录吗？')) return;
  try {
    const r = await fetch(API + '/contacts/' + currentContactId, {
      method: 'DELETE', credentials: 'include'
    });
    const d = await r.json();
    if (d.success) { showToast('已删除'); closeModal(); loadContacts(); }
  } catch(e) { showToast('删除失败'); }
}

function addTag() {
  const input = document.getElementById('new-tag-input');
  const tag = input.value.trim();
  if (tag && !currentTags.includes(tag)) {
    currentTags.push(tag);
    input.value = '';
    showDetail(currentContactId); // re-render
  }
}

async function removeTag(tag) {
  currentTags = currentTags.filter(t => t !== tag);
  showDetail(currentContactId); // re-render
}

function closeModal() {
  document.getElementById('modal-overlay').style.display = 'none';
  document.getElementById('detail-modal').style.display = 'none';
}

// --- Helpers ---
function esc(s) { const d=document.createElement('div'); d.textContent=s||''; return d.innerHTML; }
function statusLabel(s) { return {new:'🆕 新联络',contacted:'📞 已联系',in_progress:'🔄 进行中',resolved:'✅ 已解决',archived:'📦 已归档'}[s]||s; }
function urgencyLabel(u) { return {urgent:'🔴 紧急',high:'🟠 高',normal:'🔵 普通',low:'🟢 低'}[u]||u; }
function showToast(msg) { const t=document.getElementById('toast'); t.textContent=msg; t.style.display='block'; setTimeout(()=>t.style.display='none', 3000); }

// --- Init ---
document.getElementById('password').addEventListener('keydown', e => { if(e.key==='Enter') doLogin(); });
checkAuth();
</script>
</body>
</html>"""

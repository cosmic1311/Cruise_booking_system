html = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>Cruise Booking System</title>
  <style>
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    :root{
      --bg:#0f1117;--surface:#1a1d27;--card:#22263a;--border:#2e3350;
      --accent:#4f8ef7;--success:#22c55e;--danger:#ef4444;--warn:#f59e0b;
      --text:#e2e8f0;--muted:#8892a4;--radius:10px;
    }
    body{font-family:"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh}
    nav{background:var(--surface);border-bottom:1px solid var(--border);padding:0 2rem;display:flex;align-items:center;position:sticky;top:0;z-index:100}
    .nav-brand{font-size:1.1rem;font-weight:700;color:var(--accent);padding:1rem 1.5rem 1rem 0;margin-right:1rem;border-right:1px solid var(--border);white-space:nowrap}
    nav button{background:none;border:none;color:var(--muted);padding:1rem 1.2rem;cursor:pointer;font-size:.9rem;font-weight:500;border-bottom:3px solid transparent;transition:color .2s,border-color .2s}
    nav button:hover{color:var(--text)}
    nav button.active{color:var(--accent);border-bottom-color:var(--accent)}
    .nav-health{margin-left:auto;display:flex;align-items:center;gap:.5rem;font-size:.8rem;color:var(--muted)}
    .dot{width:8px;height:8px;border-radius:50%;background:var(--muted)}
    .dot.healthy{background:var(--success)}
    main{max-width:900px;margin:0 auto;padding:2rem 1.5rem}
    section{display:none}
    section.active{display:block}
    h1{font-size:1.5rem;font-weight:700;margin-bottom:.4rem}
    h2{font-size:1rem;font-weight:500;margin-bottom:1.2rem;color:var(--muted)}
    .page-header{margin-bottom:1.8rem}
    .card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:1.2rem 1.5rem;margin-bottom:1rem}
    .card-title{font-weight:700;font-size:1rem;margin-bottom:.2rem}
    .card-sub{color:var(--muted);font-size:.85rem;margin-bottom:.8rem}
    .badge{display:inline-block;padding:.2rem .6rem;border-radius:20px;font-size:.75rem;font-weight:600}
    .badge-green{background:#14532d;color:#86efac}
    .badge-red{background:#450a0a;color:#fca5a5}
    .badge-yellow{background:#422006;color:#fcd34d}
    .meta-row{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;font-size:.85rem;color:var(--muted);margin-bottom:.8rem}
    .meta-row span strong{color:var(--text)}
    .cap-bar{height:4px;background:var(--border);border-radius:2px;overflow:hidden;margin-top:.6rem}
    .cap-bar-fill{height:100%;border-radius:2px;transition:width .4s}
    .form-card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:1.5rem}
    .field{margin-bottom:1.1rem}
    label{display:block;font-size:.85rem;color:var(--muted);margin-bottom:.4rem;font-weight:500}
    input,select{width:100%;background:var(--surface);border:1px solid var(--border);border-radius:6px;color:var(--text);padding:.55rem .8rem;font-size:.9rem;outline:none;transition:border-color .2s}
    input:focus,select:focus{border-color:var(--accent)}
    input::placeholder{color:var(--muted)}
    .checkbox-row{display:flex;align-items:center;gap:.6rem;font-size:.9rem;margin-bottom:.5rem;cursor:pointer}
    .checkbox-row input[type=checkbox]{width:auto}
    .btn{display:inline-flex;align-items:center;gap:.4rem;padding:.55rem 1.2rem;border-radius:6px;border:none;font-size:.9rem;font-weight:600;cursor:pointer;transition:opacity .15s,transform .1s}
    .btn:active{transform:scale(.98)}
    .btn:disabled{opacity:.5;cursor:not-allowed}
    .btn-primary{background:var(--accent);color:#fff}
    .btn-primary:hover:not(:disabled){opacity:.88}
    .btn-danger{background:var(--danger);color:#fff}
    .btn-danger:hover:not(:disabled){opacity:.88}
    .btn-outline{background:transparent;border:1px solid var(--border);color:var(--text)}
    .btn-outline:hover{border-color:var(--accent);color:var(--accent)}
    .btn-sm{padding:.3rem .7rem;font-size:.8rem}
    #passenger-list{display:flex;flex-direction:column;gap:.6rem;margin-bottom:.8rem}
    .pax-row{display:grid;grid-template-columns:1fr 100px auto;gap:.6rem;align-items:center}
    .alert{padding:.8rem 1rem;border-radius:6px;font-size:.9rem;margin-top:1rem;display:none}
    .alert.show{display:block}
    .alert-error{background:#450a0a;border:1px solid #7f1d1d;color:#fca5a5}
    .alert-success{background:#052e16;border:1px solid #14532d;color:#86efac}
    .breakdown-table{width:100%;border-collapse:collapse;font-size:.9rem}
    .breakdown-table td{padding:.45rem .2rem;border-bottom:1px solid var(--border)}
    .breakdown-table td:last-child{text-align:right;font-variant-numeric:tabular-nums}
    .breakdown-table .total-row td{font-weight:700;color:var(--accent);font-size:1rem;border-bottom:none}
    .breakdown-table .section-sep td{padding-top:.9rem;color:var(--muted);font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}
    .passenger-tags{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.6rem}
    .pax-tag{background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:.3rem .7rem;font-size:.82rem}
    .loading{color:var(--muted);font-size:.9rem;padding:1rem 0}
    hr{border:none;border-top:1px solid var(--border);margin:1.5rem 0}
  </style>
</head>
<body>

<!-- NAV -->
<nav>
  <div class="nav-brand">&#x1F6A2; Cruise Booking</div>
  <button class="active" id="nav-cruises"     onclick="showSection('cruises',this)">Browse Cruises</button>
  <button             id="nav-new-booking" onclick="showSection('new-booking',this)">New Booking</button>
  <button             id="nav-lookup"      onclick="showSection('lookup',this)">Booking Lookup</button>
  <button             id="nav-customer"    onclick="showSection('customer',this)">Customer Lookup</button>
  <div class="nav-health"><div class="dot" id="hdot"></div><span id="htext">checking...</span></div>
</nav>

<main>

  <!-- BROWSE CRUISES -->
  <section id="cruises" class="active">
    <div class="page-header">
      <h1>Available Cruises</h1>
      <h2>Live inventory — capacity updates after each booking</h2>
    </div>
    <div id="cruise-list"><p class="loading">Loading cruises...</p></div>
    <button class="btn btn-outline btn-sm" onclick="loadCruises()" style="margin-top:.5rem">&#8635; Refresh</button>
  </section>

  <!-- NEW BOOKING -->
  <section id="new-booking">
    <div class="page-header"><h1>New Booking</h1><h2>Reserve your cruise below</h2></div>
    <div class="form-card">
      <div class="field">
        <label for="f-cruise">Cruise</label>
        <select id="f-cruise"><option value="">— select a cruise —</option></select>
      </div>
      <div class="field">
        <label for="f-customer">Customer ID <span style="color:var(--muted);font-weight:400">(1 = Alice, 2 = Bob — or look one up on the Customer tab)</span></label>
        <input type="number" id="f-customer" placeholder="e.g. 1" min="1"/>
      </div>
      <div class="field">
        <label>Passengers <span style="color:var(--muted);font-weight:400">(1–6, at least 1 adult age &#8805; 18)</span></label>
        <div id="passenger-list">
          <div class="pax-row">
            <input type="text" placeholder="Passenger name" class="pax-name"/>
            <input type="number" placeholder="Age" class="pax-age" min="0" max="150"/>
            <button class="btn btn-danger btn-sm" onclick="removePax(this)">&#x2715;</button>
          </div>
        </div>
        <button class="btn btn-outline btn-sm" onclick="addPax()">+ Add Passenger</button>
      </div>
      <hr/>
      <div class="field">
        <label>Optional Services</label>
        <label class="checkbox-row"><input type="checkbox" id="svc-ins"/> Insurance — $80 / passenger</label>
        <label class="checkbox-row"><input type="checkbox" id="svc-wifi"/> Wi-Fi — $15 / passenger / night</label>
        <label class="checkbox-row"><input type="checkbox" id="svc-exc"/> Shore Excursion — $120 / passenger</label>
      </div>
      <div class="field">
        <label for="f-promo">Promo Code <span style="color:var(--muted);font-weight:400">(optional — try SUMMER10, FIRST150, CREW25)</span></label>
        <input type="text" id="f-promo" placeholder="e.g. SUMMER10"/>
      </div>
      <button class="btn btn-primary" id="submit-btn" onclick="submitBooking()">Book Now</button>
      <div class="alert alert-error"   id="book-err"></div>
      <div class="alert alert-success" id="book-ok"></div>
    </div>
    <div id="confirm-box" style="display:none;margin-top:1.5rem"></div>
  </section>

  <!-- BOOKING LOOKUP -->
  <section id="lookup">
    <div class="page-header">
      <h1>Booking Lookup</h1>
      <h2>Retrieve a booking by ID — shows the immutable stored price snapshot</h2>
    </div>
    <div class="form-card" style="display:flex;gap:.8rem;align-items:flex-end">
      <div class="field" style="flex:1;margin:0">
        <label for="lookup-id">Booking ID</label>
        <input type="number" id="lookup-id" placeholder="e.g. 1" min="1"/>
      </div>
      <button class="btn btn-primary" onclick="lookupBooking()">Look Up</button>
    </div>
    <div class="alert alert-error" id="lookup-err" style="margin-top:.8rem"></div>
    <div id="lookup-result" style="margin-top:1rem"></div>
  </section>

  <!-- CUSTOMER LOOKUP -->
  <section id="customer">
    <div class="page-header">
      <h1>Customer Lookup</h1>
      <h2>Find a customer by ID</h2>
    </div>
    <div class="form-card" style="display:flex;gap:.8rem;align-items:flex-end">
      <div class="field" style="flex:1;margin:0">
        <label for="cust-id">Customer ID</label>
        <input type="number" id="cust-id" placeholder="e.g. 1" min="1"/>
      </div>
      <button class="btn btn-primary" onclick="lookupCustomer()">Look Up</button>
    </div>
    <div class="alert alert-error" id="cust-err" style="margin-top:.8rem"></div>
    <div id="cust-result" style="margin-top:1rem"></div>
  </section>

</main>

<script>
const API = 'http://127.0.0.1:8000';

/* ── Helpers ──────────────────────────────────────────────────────────── */
async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, { headers: {'Content-Type':'application/json'}, ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw { status: res.status, detail: data.detail || JSON.stringify(data) };
  return data;
}

function money(v) {
  return '$' + parseFloat(v).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function showSection(id, btn) {
  document.querySelectorAll('section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('nav button').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  if (btn) btn.classList.add('active');
  if (id === 'new-booking') populateCruises();
}

function setAlert(id, msg, show) {
  const el = document.getElementById(id);
  el.textContent = msg;
  el.classList.toggle('show', !!show);
}

/* ── Health Check  GET / ─────────────────────────────────────────────── */
async function checkHealth() {
  try {
    const d = await apiFetch('/');
    document.getElementById('hdot').className = 'dot healthy';
    document.getElementById('htext').textContent = d.status + ' v' + d.version;
  } catch {
    document.getElementById('hdot').className = 'dot';
    document.getElementById('htext').textContent = 'offline';
  }
}

/* ── Browse Cruises  GET /cruises/ ───────────────────────────────────── */
async function loadCruises() {
  const el = document.getElementById('cruise-list');
  el.innerHTML = '<p class="loading">Loading...</p>';
  try {
    const cruises = await apiFetch('/cruises/');
    el.innerHTML = cruises.map(c => {
      const pct = c.capacity === 0 ? 0 : Math.min(100, Math.round(c.capacity / 20 * 100));
      const col = c.capacity === 0 ? '#ef4444' : c.capacity <= 2 ? '#f59e0b' : '#22c55e';
      const badge = c.capacity === 0
        ? '<span class="badge badge-red">FULL</span>'
        : c.capacity <= 2
          ? '<span class="badge badge-yellow">' + c.capacity + ' spot' + (c.capacity > 1 ? 's' : '') + ' left</span>'
          : '<span class="badge badge-green">' + c.capacity + ' spots left</span>';
      return '<div class="card">'
        + '<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem">'
        + '<div><div class="card-title">' + c.ship_name + '</div><div class="card-sub">' + c.cruise_line + '</div></div>'
        + badge + '</div>'
        + '<div class="meta-row">'
        + '<span>&#127757; <strong>' + c.destination + '</strong></span>'
        + '<span>&#127769; <strong>' + c.nights + '</strong> nights</span>'
        + '<span>&#128181; Adult fare: <strong>' + money(c.adult_fare) + '</strong></span>'
        + '<span>ID: <strong>' + c.id + '</strong></span>'
        + '</div>'
        + '<div class="cap-bar"><div class="cap-bar-fill" style="width:' + pct + '%;background:' + col + '"></div></div>'
        + '</div>';
    }).join('');
  } catch (e) {
    el.innerHTML = '<div class="alert alert-error show">Failed to load: ' + (e.detail || 'Server offline') + '</div>';
  }
}

/* ── Cruise dropdown  GET /cruises/ ──────────────────────────────────── */
async function populateCruises() {
  const sel = document.getElementById('f-cruise');
  try {
    const cruises = await apiFetch('/cruises/');
    sel.innerHTML = '<option value="">— select a cruise —</option>'
      + cruises.map(c =>
          '<option value="' + c.id + '"' + (c.capacity === 0 ? ' disabled' : '') + '>'
          + c.ship_name + ' (' + c.cruise_line + ') — ' + c.destination
          + ' — ' + c.nights + 'n — ' + money(c.adult_fare)
          + ' — ' + (c.capacity === 0 ? 'FULL' : c.capacity + ' spots')
          + '</option>'
        ).join('');
  } catch { /* silent fallback */ }
}

/* ── Add / Remove passengers ─────────────────────────────────────────── */
function addPax() {
  const list = document.getElementById('passenger-list');
  const row  = document.createElement('div');
  row.className = 'pax-row';
  row.innerHTML = '<input type="text" placeholder="Passenger name" class="pax-name"/>'
    + '<input type="number" placeholder="Age" class="pax-age" min="0" max="150"/>'
    + '<button class="btn btn-danger btn-sm" onclick="removePax(this)">&#x2715;</button>';
  list.appendChild(row);
}

function removePax(btn) {
  const list = document.getElementById('passenger-list');
  if (list.children.length > 1) btn.closest('.pax-row').remove();
}

/* ── Submit Booking  POST /bookings/ ─────────────────────────────────── */
async function submitBooking() {
  setAlert('book-err', '', false);
  setAlert('book-ok',  '', false);
  document.getElementById('confirm-box').style.display = 'none';

  const cruiseId = parseInt(document.getElementById('f-cruise').value);
  const custId   = parseInt(document.getElementById('f-customer').value);
  const promo    = document.getElementById('f-promo').value.trim();

  const passengers = [];
  document.querySelectorAll('.pax-row').forEach(r => {
    const name = r.querySelector('.pax-name').value.trim();
    const age  = parseInt(r.querySelector('.pax-age').value);
    if (name && !isNaN(age)) passengers.push({ name, age });
  });

  if (!cruiseId)             return setAlert('book-err', 'Please select a cruise.', true);
  if (!custId || custId < 1) return setAlert('book-err', 'Enter a valid Customer ID.', true);
  if (!passengers.length)    return setAlert('book-err', 'Add at least 1 passenger with a name and age.', true);

  const btn = document.getElementById('submit-btn');
  btn.disabled = true;
  btn.textContent = 'Booking...';

  try {
    const b = await apiFetch('/bookings/', {
      method: 'POST',
      body: JSON.stringify({
        customer_id: custId,
        cruise_id:   cruiseId,
        passengers,
        services: {
          insurance:       document.getElementById('svc-ins').checked,
          wifi:            document.getElementById('svc-wifi').checked,
          shore_excursion: document.getElementById('svc-exc').checked,
        },
        promo_code: promo || null,
      }),
    });
    setAlert('book-ok', 'Booking #' + b.id + ' confirmed!', true);
    showSnapshot('confirm-box', b, true);
    loadCruises(); // refresh capacity
  } catch (e) {
    setAlert('book-err', 'Error ' + e.status + ': ' + e.detail, true);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Book Now';
  }
}

/* ── Render price snapshot ───────────────────────────────────────────── */
function showSnapshot(containerId, b, isNew) {
  const pb = b.price_breakdown;

  const tags = b.passengers.map(p =>
    '<div class="pax-tag"><strong>' + p.name + '</strong> &nbsp;age ' + p.age
    + ' &middot; ' + p.passenger_type + ' &middot; ' + money(p.fare_amount) + '</div>'
  ).join('');

  const grp = parseFloat(pb.group_discount_pct) > 0
    ? '<tr><td>Group Discount (' + parseFloat(pb.group_discount_pct) + '%)</td><td>&minus; ' + money(pb.group_discount_amt) + '</td></tr>'
    : '';

  let svc = '';
  if (parseFloat(pb.services_total) > 0) {
    svc = '<tr class="section-sep"><td colspan="2">Services</td></tr>';
    if (parseFloat(pb.insurance_total)  > 0) svc += '<tr><td>Insurance</td><td>' + money(pb.insurance_total) + '</td></tr>';
    if (parseFloat(pb.wifi_total)       > 0) svc += '<tr><td>Wi-Fi</td><td>'      + money(pb.wifi_total)      + '</td></tr>';
    if (parseFloat(pb.excursion_total)  > 0) svc += '<tr><td>Shore Excursion</td><td>' + money(pb.excursion_total) + '</td></tr>';
  }

  const prm = pb.promo_code
    ? '<tr><td>Promo (' + pb.promo_code + ')</td><td>&minus; ' + money(pb.promo_discount_amt) + '</td></tr>'
    + '<tr><td>Net Amount</td><td>' + money(pb.net_amount) + '</td></tr>'
    : '';

  const title = isNew
    ? '<div class="card-title" style="color:var(--success)">&#10003; Booking Confirmed</div>'
    : '<div class="card-title">Booking #' + b.id + '</div>';

  document.getElementById(containerId).innerHTML =
    '<div class="card" style="border-color:' + (isNew ? '#14532d' : 'var(--border)') + '">'
    + '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem">'
    + '<div>' + title + '<div class="card-sub">Booking #' + b.id + ' &middot; ' + new Date(b.booking_date).toLocaleString() + '</div></div>'
    + '<span class="badge badge-green">' + b.status + '</span></div>'
    + '<div class="meta-row">'
    + '<span>Customer: <strong>' + b.customer_id + '</strong></span>'
    + '<span>Cruise: <strong>' + b.cruise_id + '</strong></span>'
    + '<span>Passengers: <strong>' + b.passenger_count + '</strong></span>'
    + '<span>Nights: <strong>' + pb.cruise_nights_at_booking + '</strong></span>'
    + '</div>'
    + '<div class="passenger-tags">' + tags + '</div>'
    + '<hr/>'
    + '<table class="breakdown-table">'
    + '<tr class="section-sep"><td colspan="2">Cruise Fare</td></tr>'
    + '<tr><td>Adult Fare at Booking</td><td>' + money(pb.cruise_adult_fare_at_booking) + '</td></tr>'
    + '<tr><td>Raw Cruise Fare</td><td>'        + money(pb.raw_cruise_fare)              + '</td></tr>'
    + grp
    + '<tr><td>Discounted Cruise Fare</td><td>' + money(pb.discounted_cruise_fare)       + '</td></tr>'
    + svc
    + '<tr class="section-sep"><td colspan="2">Totals</td></tr>'
    + '<tr><td>Subtotal</td><td>'                + money(pb.subtotal)                    + '</td></tr>'
    + prm
    + '<tr><td>Tax (' + Math.round(parseFloat(pb.tax_rate) * 100) + '%)</td><td>' + money(pb.tax_amount) + '</td></tr>'
    + '<tr class="total-row"><td>Final Total</td><td>' + money(pb.final_total) + '</td></tr>'
    + '</table></div>';

  document.getElementById(containerId).style.display = 'block';
  if (isNew) document.getElementById(containerId).scrollIntoView({ behavior: 'smooth' });
}

/* ── Booking Lookup  GET /bookings/{id} ──────────────────────────────── */
async function lookupBooking() {
  const id = document.getElementById('lookup-id').value.trim();
  setAlert('lookup-err', '', false);
  document.getElementById('lookup-result').innerHTML = '';
  if (!id) return setAlert('lookup-err', 'Enter a Booking ID.', true);
  try {
    const b = await apiFetch('/bookings/' + id);
    showSnapshot('lookup-result', b, false);
  } catch (e) {
    setAlert('lookup-err', 'Error ' + e.status + ': ' + e.detail, true);
  }
}

/* ── Customer Lookup  GET /customers/{id} ────────────────────────────── */
async function lookupCustomer() {
  const id = document.getElementById('cust-id').value.trim();
  setAlert('cust-err', '', false);
  document.getElementById('cust-result').innerHTML = '';
  if (!id) return setAlert('cust-err', 'Enter a Customer ID.', true);
  try {
    const c = await apiFetch('/customers/' + id);
    document.getElementById('cust-result').innerHTML =
      '<div class="card">'
      + '<div class="card-title">' + c.name + '</div>'
      + '<div class="card-sub">' + c.email + '</div>'
      + '<div class="meta-row" style="margin-top:.5rem">'
      + '<span>ID: <strong>' + c.id + '</strong></span>'
      + '<span>Member since: <strong>' + new Date(c.created_at).toLocaleDateString() + '</strong></span>'
      + '</div></div>';
  } catch (e) {
    setAlert('cust-err', 'Error ' + e.status + ': ' + e.detail, true);
  }
}

/* ── Init ────────────────────────────────────────────────────────────── */
checkHealth();
loadCruises();
setInterval(checkHealth, 30000);
</script>
</body>
</html>"""

import os
os.makedirs('frontend', exist_ok=True)
with open('frontend/index.html', 'w', encoding='utf-8') as f:
    f.write(html)
print('OK — written', len(html), 'bytes to frontend/index.html')

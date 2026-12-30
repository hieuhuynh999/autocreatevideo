export const DASHBOARD_HTML = `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Văn phòng Hiếu Huỳnh</title>
  <style>
    :root {
      --bg:#070b14; --floor:#10182a; --panel:#162033; --line:#2a3b58;
      --text:#eef4ff; --muted:#93a4c0; --ok:#3dbe7a; --bad:#e06b6b; --acc:#6ec8ff;
      --wire:#4de2ff; --desk:#4a3428; --lamp:#ffd27a;
    }
    * { box-sizing:border-box; }
    body {
      margin:0; color:var(--text); font:15px/1.45 "Segoe UI", system-ui, sans-serif;
      background:
        radial-gradient(1200px 500px at 50% -10%, #1a2c4d 0%, transparent 55%),
        linear-gradient(#070b14, #0b1220 40%, #070b14);
    }
    header, main { max-width:1240px; margin:0 auto; padding:18px 18px 8px; }
    h1 { margin:0; font-size:28px; letter-spacing:.02em; }
    h2 { margin:0 0 10px; font-size:17px; }
    p { margin:6px 0; }
    .muted { color:var(--muted); }
    .top { display:flex; justify-content:space-between; gap:16px; flex-wrap:wrap; align-items:flex-end; }
    .clockbox { background:rgba(22,32,51,.9); border:1px solid var(--line); border-radius:16px; padding:12px 16px; min-width:240px; }
    .clock { font-size:32px; font-weight:700; letter-spacing:.06em; }
    .row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-top:12px; }
    button, select { background:#1b2740; color:var(--text); border:1px solid var(--line); border-radius:10px; padding:8px 12px; cursor:pointer; }
    button.primary { background:#1d4f86; border-color:#3d7ec0; }
    .stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin-top:14px; }
    .stat, .card { background:rgba(22,32,51,.92); border:1px solid var(--line); border-radius:16px; padding:12px 14px; }
    .stat b { display:block; font-size:20px; margin-top:4px; }
    .floors { display:flex; gap:8px; flex-wrap:wrap; margin:16px 0 8px; }
    .floors button.on { background:#234e86; border-color:#6ec8ff; }
    .office {
      position:relative; margin-top:8px; padding:16px 12px 18px;
      background:
        linear-gradient(180deg, rgba(255,210,122,.05), transparent 30%),
        repeating-linear-gradient(90deg, #132033 0 48px, #101b2d 48px 96px);
      border:1px solid #314664; border-radius:22px; overflow:hidden;
    }
    .rail { position:relative; height:54px; margin:2px 0 8px; }
    .office:before {
      content:""; position:absolute; inset:0;
      background:radial-gradient(circle at 20% 0, rgba(255,210,122,.12), transparent 28%),
                 radial-gradient(circle at 80% 0, rgba(110,200,255,.1), transparent 26%);
      pointer-events:none;
    }
    .wires { display:block; width:100%; height:54px; pointer-events:none; margin:0 0 4px; }
    .wire { fill:none; stroke:var(--wire); stroke-width:3; stroke-linecap:round; opacity:.85; filter:drop-shadow(0 0 6px #4de2ff); }
    .wire.back { stroke:#ffb15c; filter:drop-shadow(0 0 6px #ffb15c); stroke-dasharray:7 7; }
    .packet { fill:#fff; }
    .desks, .metas { position:relative; display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:10px; z-index:1; }
    .line { display:flex; align-items:stretch; gap:0; }
    .desk {
      flex:1; min-height:0; padding:10px 8px 12px; text-align:center;
      background:linear-gradient(180deg, rgba(18,28,46,.2), rgba(12,18,30,.55));
      border:1px solid rgba(80,110,150,.35); border-radius:18px;
    }
    .connector {
      width:28px; height:4px; margin:auto 0; flex:0 0 28px;
      background:#4de2ff; border-radius:99px; box-shadow:0 0 10px #4de2ff;
      position:relative;
    }
    .connector:after {
      content:""; position:absolute; right:-1px; top:-4px;
      border-left:8px solid #4de2ff; border-top:6px solid transparent; border-bottom:6px solid transparent;
    }
    .returns { display:flex; gap:10px; flex-wrap:wrap; margin-top:10px; }
    .returns span { border:1px dashed #ffb15c; color:#ffd7a8; border-radius:999px; padding:4px 10px; font-size:12px; }
    .desk .meta { position:relative; z-index:3; background:rgba(10,16,28,.72); border-radius:12px; padding:8px 6px 4px; }
    .desk.working { box-shadow:0 0 0 1px #6ec8ff, 0 0 24px rgba(110,200,255,.18); }
    .desk.resting { opacity:.78; }
    .desk.blocked { box-shadow:0 0 0 1px #e06b6b; }
    .robot { width:148px; height:148px; margin:0 auto; display:block; }
    .screen { animation:none; }
    .desk.working .screen { animation:glow 1.2s ease-in-out infinite; }
    .desk.working .arm { animation:type 0.45s ease-in-out infinite alternate; transform-origin:70px 78px; }
    @keyframes glow { 50% { filter:brightness(1.45); } }
    @keyframes type { from { transform:translateY(0); } to { transform:translateY(2px); } }
    .name { font-weight:700; margin-top:4px; }
    .duty { font-size:12px; margin-top:2px; }
    .bar { height:7px; background:#24344d; border-radius:99px; overflow:hidden; margin-top:8px; }
    .bar > span { display:block; height:100%; background:linear-gradient(90deg,#3dbe7a,#6ec8ff); }
    .ok { color:var(--ok); } .bad { color:var(--bad); } .acc { color:var(--acc); }
    .standing { margin-top:12px; border-radius:16px; padding:12px 14px; border:1px solid var(--line); background:rgba(22,32,51,.92); }
    .standing.reward { box-shadow:0 0 0 1px #3dbe7a; }
    .standing.risk { box-shadow:0 0 0 1px #e06b6b; }
    .skill { font-size:12px; margin-top:6px; color:#d5e4ff; }
    .grid2 { display:grid; grid-template-columns:1.2fr .8fr; gap:12px; margin-top:14px; }
    ul { margin:8px 0 0; padding-left:18px; }
    #banner { color:#ffd27a; }
    @media (max-width: 980px) {
      .stats, .grid2 { grid-template-columns:1fr; }
      .line { flex-direction:column; }
      .connector { width:4px; height:22px; flex-basis:22px; margin:0 auto; }
      .connector:after { right:-4px; top:auto; bottom:-1px; border-left:6px solid transparent; border-right:6px solid transparent; border-top:8px solid #4de2ff; border-bottom:0; }
    }
  </style>
</head>
<body>
  <header>
    <div class="top">
      <div>
        <h1>Văn phòng Hiếu Huỳnh</h1>
        <p class="muted">07:00 mỗi ngày từng robot cập nhật skill. 08:00 Bé Vui English và Hiếu IoT làm video rồi đăng. 18:00 giờ Việt Nam, sáng bên Mỹ, AMERICAN DATA DAILY lấy tin mới nhất trong ngày rồi mới làm video.</p>
      </div>
      <div class="clockbox">
        <div class="muted" id="weekday">Hôm nay</div>
        <div class="clock" id="clock">--:--</div>
        <div id="shiftLabel" class="acc">Đang tải ca làm</div>
      </div>
    </div>
    <div class="stats">
      <div class="stat"><span class="muted">Gói tháng</span><b>20 USD</b></div>
      <div class="stat"><span class="muted">Còn lại tháng</span><b id="remainUsd">--</b></div>
      <div class="stat"><span class="muted">Lương token hôm nay</span><b id="todayPay">--</b></div>
      <div class="stat"><span class="muted">Robot đang làm</span><b id="workingCount">--</b></div>
    </div>
    <div class="standing" id="standingBox">Đang tải mục tiêu công ty.</div>
    <div class="row">
      <select id="channel"></select>
      <button class="primary" id="preview">Xem robot làm việc</button>
      <button id="run">Làm hết vòng kênh này</button>
      <button id="failReview">Thử Review chưa đạt</button>
      <button id="failCompare">Thử Compare chưa đạt</button>
      <button id="weekly">Review Weekly</button>
      <button id="pause">Pause / Resume</button>
      <button id="reset">Reset ngày xem thử</button>
      <button id="skills">Cập nhật skill hôm nay</button>
    </div>
    <p id="banner" hidden></p>
  </header>
  <main>
    <div class="floors" id="floors"></div>
    <section class="office" id="office">
      <div class="line" id="desks"></div>
      <div class="returns">
        <span>Review chưa đạt → trả về Create</span>
        <span>Compare chưa đạt → trả về Review</span>
        <span>Review Weekly → giao hướng cho Create</span>
      </div>
    </section>
    <section class="grid2">
      <div class="card">
        <h2 id="loopTitle">Ca hôm nay</h2>
        <div id="loop"></div>
      </div>
      <div class="card">
        <h2>Lương token từng robot</h2>
        <div id="payBox" class="muted">Mỗi sáng cấp lương. Hết lương thì nghỉ, không làm thêm.</div>
      </div>
    </section>
    <section class="grid2">
      <div class="card">
        <h2>Mục tiêu kênh</h2>
        <div id="goalBox" class="muted">Đang tải mục tiêu.</div>
      </div>
      <div class="card">
        <h2>Skill từng robot</h2>
        <div id="skillBox" class="muted">Từ 07:00 giờ Việt Nam mỗi ngày, từng robot tự cập nhật skill. Skill chỉ tiến lên.</div>
      </div>
    </section>
    <section class="card" style="margin-top:12px">
      <h2 id="chatTitle">Chat với agent</h2>
      <div id="chatBox" class="muted">Chọn Chat trên một robot để hỏi đúng agent đó.</div>
      <p><input id="chatInput" placeholder="Nhắn cho agent đang chọn" style="width:70%;padding:8px;border-radius:8px;border:1px solid #2a3b58;background:#1b2740;color:#eef4ff" /> <button id="chatSend">Gửi</button></p>
    </section>
    <section class="card" style="margin-top:12px">
      <h2>Agent chạy riêng</h2>
      <div id="mindBox" class="muted">Output của robot vừa chạy được giao làm input cho robot kế tiếp. Robot sau chỉ làm khi đã nhận hàng.</div>
    </section>
    <section class="card" style="margin-top:12px">
      <h2>Review Weekly</h2>
      <div id="weeklyBox" class="muted">Chưa chạy.</div>
    </section>
    <section class="card" style="margin-top:12px">
      <h2>Mail</h2>
      <div id="mailBox" class="muted">Chỉ gửi phần đăng và Review Weekly.</div>
    </section>
    <section class="card" style="margin-top:12px; margin-bottom:24px">
      <h2>Nhật ký</h2>
      <div id="events"></div>
    </section>
  </main>
  <script>
    const state = { data: null, channel: "american-data-daily", chatAgent: "" };
    const $ = (id) => document.getElementById(id);
    const COLORS = { create:"#4de2ff", review:"#ffd27a", compare:"#c7a6ff", post:"#3dbe7a", "review-weekly":"#ffb15c" };
    async function api(path, body) {
      const res = await fetch(path, body ? { method:"POST", headers:{ "content-type":"application/json" }, body: JSON.stringify(body) } : {});
      state.data = await res.json();
      render();
    }
    function runOf(channelId) {
      const date = state.data.today;
      return state.data.runs[channelId + ":" + date] || { step:"idle", reports:{}, attempts:0 };
    }
    function wallet(agentId) {
      return (state.data.payroll && state.data.payroll.wallets[agentId]) || { salaryTokens:0, usedTokens:0, salaryUsd:0, usedUsd:0 };
    }
    function dutyOf(agent, run) {
      const office = state.data.office || {};
      if (state.data.paused) return "paused";
      if (office.shift !== "open") return "resting";
      const w = wallet(agent.id);
      if (w.usedTokens >= w.salaryTokens) return "blocked";
      if (agent.role === "review-weekly") {
        if (state.data.weekly[agent.channelId]) return "waiting";
        const clock = office.clock || "00:00";
        return clock >= "16:00" && clock < "17:00" ? "working" : "waiting";
      }
      if (agent.channelId === "american-data-daily" && agent.role === "create" && run.reports && run.reports.create && run.reports.create.verdict === "fail") return "news";
      if (run.step === agent.role || (run.step === "idle" && agent.role === "create")) return "working";
      if (run.step === "posted" || run.step === "blocked") return "waiting";
      return "waiting";
    }
    function robotSvg(role, duty) {
      const color = COLORS[role] || "#6ec8ff";
      const eye = duty === "resting" ? "#6b7c99" : "#eaffff";
      const screen = duty === "working" ? color : "#314664";
      return '<svg class="robot" viewBox="0 0 140 140" aria-hidden="true">'
        + '<ellipse cx="70" cy="132" rx="40" ry="5" fill="#000" opacity=".28"/>'
        + '<rect x="22" y="96" width="96" height="12" rx="3" fill="#6a4a38"/>'
        + '<rect x="30" y="106" width="8" height="18" fill="#3b2a22"/>'
        + '<rect x="102" y="106" width="8" height="18" rx="1" fill="#3b2a22"/>'
        + '<circle cx="70" cy="36" r="18" fill="#e7eef8"/>'
        + '<rect x="54" y="32" width="32" height="12" rx="6" fill="#1a2436"/>'
        + '<circle cx="63" cy="38" r="2.6" fill="'+eye+'"/>'
        + '<circle cx="77" cy="38" r="2.6" fill="'+eye+'"/>'
        + '<rect x="66" y="16" width="8" height="10" rx="2" fill="'+color+'"/>'
        + '<circle cx="70" cy="14" r="3.4" fill="'+color+'"/>'
        + '<rect x="48" y="54" width="44" height="28" rx="10" fill="'+color+'"/>'
        + '<rect class="arm" x="34" y="62" width="12" height="22" rx="6" fill="#e7eef8"/>'
        + '<rect class="arm" x="94" y="62" width="12" height="22" rx="6" fill="#e7eef8"/>'
        + '<rect x="46" y="78" width="48" height="30" rx="4" fill="#152033" stroke="'+screen+'" stroke-width="2"/>'
        + '<rect class="screen" x="51" y="83" width="38" height="18" rx="2" fill="'+screen+'"/>'
        + '<rect x="62" y="108" width="16" height="4" rx="1" fill="#8aa0bf"/>'
        + '</svg>';
    }
    function dutyText(duty) {
      if (duty === "working") return "Đang làm trên laptop";
      if (duty === "resting") return "Chờ lịch làm video";
      if (duty === "blocked") return "Hết lương token hôm nay";
      if (duty === "paused") return "CEO đang pause";
      if (duty === "news") return "Chờ tin mới nhất hôm nay";
      return "Đang chờ hàng trên dây chuyền";
    }
    function render() {
      const data = state.data;
      const office = data.office || {};
      $("clock").textContent = office.clock || "--:--";
      $("weekday").textContent = (office.weekday || "") + " · " + (office.day || "");
      const shiftText = "Web luôn mở · 07:00 skill · 08:00 Bé Vui và Hiếu IoT · 18:00 AMERICAN DATA DAILY";
      $("shiftLabel").textContent = shiftText;
      $("remainUsd").textContent = (data.remainMonthUsd ?? 20).toFixed(2) + " USD";
      const wallets = Object.values((data.payroll && data.payroll.wallets) || {});
      const todayPay = wallets.reduce((sum, w) => sum + w.salaryUsd, 0);
      $("todayPay").textContent = todayPay.toFixed(2) + " USD";
      $("channel").innerHTML = data.channels.map(c => '<option value="'+c.id+'">'+c.name+'</option>').join("");
      $("channel").value = state.channel;
      $("floors").innerHTML = data.channels.map(c => '<button data-id="'+c.id+'" class="'+(c.id===state.channel?"on":"")+'">'+c.name+'</button>').join("");
      [...$("floors").querySelectorAll("button")].forEach(btn => btn.onclick = () => { state.channel = btn.dataset.id; render(); });
      const run = runOf(state.channel);
      const agents = data.agents.filter(a => a.channelId === state.channel);
      let working = 0;
      $("desks").innerHTML = agents.map((agent, index) => {
        const duty = dutyOf(agent, run);
        if (duty === "working") working += 1;
        const w = wallet(agent.id);
        const pct = w.salaryTokens ? Math.min(100, Math.round(w.usedTokens / w.salaryTokens * 100)) : 0;
        const report = agent.role === "review-weekly" ? (data.weekly[agent.channelId] && data.weekly[agent.channelId].summary) : (run.reports[agent.role] && run.reports[agent.role].summary);
        const book = (data.skills && data.skills[agent.id]) || { level:10, lastFinding:"", lastUpdateDay:"", lastError:"" };
        const inbox = (data.inbox && data.inbox[agent.id]) || null;
        const morning = (data.morningTasks && data.morningTasks[agent.id]) || null;
        const card = '<article class="desk '+duty+'"><div class="muted">'+agent.room+'</div>'+robotSvg(agent.role, duty)
          + '<div class="name">'+agent.name+'</div><div class="duty '+(duty==="working"?"acc":duty==="blocked"?"bad":"muted")+'">'+dutyText(duty)+'</div>'
          + '<div class="muted">'+(report || agent.mission)+'</div>'
          + '<div class="muted">'+(inbox ? "Input từ "+inbox.fromAgentId+": "+(inbox.title || inbox.artifactId || inbox.note) : (agent.role==="create" && agent.channelId==="american-data-daily" ? ((data.dayNews && data.dayNews.ok) ? "Tin mới nhất hôm nay: "+data.dayNews.source+": "+data.dayNews.title : "Chờ lấy tin mới nhất hôm nay rồi mới làm video") : (agent.role==="create" ? "Input: skill sáng nay và hướng tuần" : "Chưa nhận output từ phòng trước")))+'</div>'
          + '<div class="muted">'+(Object.values(data.inbox || {}).filter(item => item.fromAgentId === agent.id).map(item => "Output đã giao cho "+item.toAgentId+": "+(item.title || item.note)).join(" · ") || "")+'</div>'
          + '<div class="skill">Skill '+book.level+(book.lastUpdateDay ? " · học "+book.lastUpdateDay : " · chưa học hôm nay")+'</div>'
          + '<div class="muted">'+(morning ? "Sáng nay tìm: "+morning.query+(morning.finding ? " · "+morning.finding : " · giữ skill cũ") : (book.lastFinding || book.lastError || "Chờ task tìm skill buổi sáng"))+'</div>'
          + '<div class="bar"><span style="width:'+pct+'%"></span></div>'
          + '<div class="muted">'+w.usedTokens.toLocaleString("vi-VN")+' / '+w.salaryTokens.toLocaleString("vi-VN")+' token</div>'
          + '<p><button data-agent="'+agent.id+'">Chạy riêng</button> <button data-chat="'+agent.id+'">Chat</button></p></article>';
        return card + (index < agents.length - 1 ? '<div class="connector" aria-hidden="true"></div>' : '');
      }).join("");
      $("workingCount").textContent = String(working) + " / 5";
      [...$("desks").querySelectorAll("button[data-agent]")].forEach(btn => btn.onclick = () => api("/api/agent", { agentId: btn.dataset.agent }));
      [...$("desks").querySelectorAll("button[data-chat]")].forEach(btn => btn.onclick = () => { state.chatAgent = btn.dataset.chat; renderChat(); });
      renderChat();
      const last = data.lastIndependent;
      const mind = last && data.minds ? data.minds[last.agentId] : null;
      $("mindBox").innerHTML = mind ? "<p><strong>"+mind.agentId+"</strong> · "+(mind.independent ? "chạy riêng" : "chạy trong dây chuyền")+" · "+(last.othersUnchanged ? "các agent khác không chạy theo" : "có agent khác bị kéo theo")+"</p><p>"+mind.memory.lastDecision+"</p><p class='muted'>Kế hoạch: "+mind.plan.join(" → ")+"</p><ul>"+mind.trace.map(step => "<li>"+step.step+(step.name ? " · "+step.name : "")+" · "+step.detail+"</li>").join("")+"</ul>" : "Bấm Chạy riêng trên một robot. Agent đó tự lập kế hoạch, gọi công cụ, nhớ việc, và tự kiểm tra. Các robot khác không chạy theo.";
      const standing = data.standing || {};
      $("standingBox").className = "standing " + (standing.status || "working");
      $("standingBox").innerHTML = "<strong>"+(standing.status === "reward" ? "Đủ điều kiện thưởng" : standing.status === "risk" ? "Nguy cơ giải thể" : "Đang chạy để đạt mục tiêu")+"</strong>"
        + "<p>"+(standing.summary || "")+"</p><p class='muted'>"+(standing.rewardNote || "")+" "+(standing.riskNote || "")+"</p>";
      const progress = (data.progress && data.progress[state.channel]) || { goals:[] };
      $("goalBox").innerHTML = (progress.goals || []).length ? "<ul>"+progress.goals.map(goal => "<li><span class='"+(goal.met?"ok":"muted")+"'>"+goal.label+"</span>: "+(goal.current ?? "chưa có số")+(goal.target != null ? " / "+goal.target : "")+" "+goal.unit+"<div class='muted'>"+goal.note+"</div></li>").join("")+"</ul>" : "Chưa có số công khai.";
      $("skillBox").innerHTML = "<ul>"+agents.map(agent => {
        const book = (data.skills && data.skills[agent.id]) || { level:10, skills:[], lastSource:"", lastFinding:"", lastError:"", genre:"" };
        const lines = (book.skills || []).map(skill => skill.name+" "+skill.level).join(" · ");
        return "<li><strong>"+agent.name+"</strong> · skill "+book.level+" · "+(book.genre || "")+"<div class='muted'>"+lines+"</div><div class='muted'>"+(book.lastSource || "chưa có nguồn")+" · "+(book.lastFinding || book.lastError || "chưa cập nhật")+"</div></li>";
      }).join("")+"</ul>";
      $("loopTitle").textContent = "Ca hôm nay · " + data.channels.find(c => c.id === state.channel).name;
      const reports = ["create","review","compare","post"].map(role => {
        const item = run.reports[role];
        if (!item) return "<li>"+role+": chưa chạy</li>";
        return "<li><strong>"+role+"</strong> · <span class='"+(item.verdict==="pass"?"ok":"bad")+"'>"+item.verdict+"</span> · "+item.summary+"</li>";
      }).join("");
      $("loop").innerHTML = "<p>Trạng thái: <span class='acc'>"+run.step+"</span>"+(run.blockedReason ? " · "+run.blockedReason : "")+"</p><ul>"+reports+"</ul>";
      $("payBox").innerHTML = "<ul>"+agents.map(agent => {
        const w = wallet(agent.id);
        return "<li>"+agent.name+": còn "+Math.max(0, w.salaryTokens-w.usedTokens).toLocaleString("vi-VN")+" token · đã dùng "+w.usedUsd.toFixed(4)+" USD</li>";
      }).join("")+"</ul><p class='muted'>Gói 20 USD chia 30 ngày và 15 robot. Làm liên tục không giới hạn sẽ hết token trước cuối tháng.</p>";
      $("banner").hidden = !data.paused;
      $("banner").textContent = data.paused ? "CEO đang pause. Robot không làm việc." : "";
      const weekly = data.weekly[state.channel];
      $("weeklyBox").innerHTML = weekly ? "<p>"+weekly.summary+"</p><ul>"+weekly.nextDirection.map(x => "<li>"+x+"</li>").join("")+"</ul>" : "Chưa chạy.";
      const mails = (data.mails || []).slice(0,8);
      $("mailBox").innerHTML = mails.length ? "<ul>"+mails.map(m => "<li><span class='"+(m.ok?"ok":"bad")+"'>"+(m.ok?"đã gửi":"chưa gửi")+"</span> · "+m.kind+" · "+m.subject+" · "+m.detail+"</li>").join("")+"</ul>" : "Chưa có mail. Chỉ gửi khi Post xong hoặc Review Weekly.";
      $("events").innerHTML = "<ul>"+data.events.filter(e => e.channelId === state.channel).slice(0,12).map(e => "<li>"+e.step+" · "+e.message+"</li>").join("")+"</ul>";
      $("pause").textContent = data.paused ? "Resume" : "Pause";
      $("preview").textContent = data.previewOffice ? "Tắt xem ca" : "Xem robot làm việc";
    }
    $("channel").onchange = (e) => { state.channel = e.target.value; render(); };
    $("run").onclick = () => api("/api/run", { channelId: state.channel });
    $("failReview").onclick = () => api("/api/run", { channelId: state.channel, forceFail: "review" });
    $("failCompare").onclick = () => api("/api/run", { channelId: state.channel, forceFail: "compare" });
    $("weekly").onclick = () => api("/api/weekly", {});
    $("pause").onclick = () => api("/api/pause", { paused: !state.data.paused });
    $("reset").onclick = () => api("/api/reset", {});
    $("preview").onclick = () => api("/api/preview", { preview: !state.data.previewOffice });
    $("skills").onclick = () => api("/api/skills", {});
    function renderChat() {
      const id = state.chatAgent;
      const lines = (state.data && state.data.chats && state.data.chats[id]) || [];
      $("chatTitle").textContent = id ? "Chat với " + id : "Chat với agent";
      $("chatBox").innerHTML = lines.length ? lines.map(line => "<p><strong>"+(line.from === "ceo" ? "Bạn" : id)+"</strong> · "+line.text+"</p>").join("") : "Chọn Chat trên một robot để hỏi đúng agent đó.";
    }
    $("chatSend").onclick = () => {
      const message = $("chatInput").value.trim();
      if (!state.chatAgent || !message) return;
      $("chatInput").value = "";
      api("/api/chat", { agentId: state.chatAgent, message });
    };
    api("/api/state");
    setInterval(() => api("/api/tick", {}), 3000);
  </script>
</body>
</html>`;

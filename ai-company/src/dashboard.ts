export const DASHBOARD_HTML = `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>CEO Dashboard · YouTube AI Company</title>
  <style>
    :root { --bg:#10141c; --card:#1a2130; --line:#2b364a; --text:#eef3fb; --muted:#9aabc4; --ok:#3dbe7a; --bad:#e06b6b; --acc:#6aa7ff; }
    * { box-sizing:border-box; }
    body { margin:0; font:15px/1.45 system-ui,sans-serif; background:var(--bg); color:var(--text); }
    header, main { max-width:1180px; margin:0 auto; padding:20px; }
    h1 { margin:0 0 6px; font-size:28px; }
    h2 { margin:0 0 10px; font-size:18px; }
    p, .muted { color:var(--muted); }
    .row { display:flex; gap:10px; flex-wrap:wrap; align-items:center; }
    button, select { background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:10px; padding:8px 12px; cursor:pointer; }
    button.primary { background:#23406e; border-color:#3d6cb3; }
    .grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }
    .rooms { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:10px; }
    .card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:14px; }
    .ok { color:var(--ok); } .bad { color:var(--bad); } .acc { color:var(--acc); }
    .pill { display:inline-block; border:1px solid var(--line); border-radius:999px; padding:2px 8px; font-size:12px; }
    ul { margin:8px 0 0; padding-left:18px; }
    @media (max-width: 900px) { .grid, .rooms { grid-template-columns:1fr; } }
  </style>
</head>
<body>
  <header>
    <h1>CEO Dashboard</h1>
    <p>Create → Review → Compare → Post. Mỗi tuần: Review Weekly. Mail chỉ gửi khi Post xong và khi Review Weekly. Bản xem thử không đăng YouTube và không đổi lịch production.</p>
    <div class="row">
      <select id="channel"></select>
      <button class="primary" id="run">Chạy vòng hôm nay</button>
      <button id="failReview">Thử Review chưa đạt</button>
      <button id="failCompare">Thử Compare chưa đạt</button>
      <button id="weekly">Chạy Review Weekly</button>
      <button id="pause">Pause / Resume</button>
      <button id="reset">Reset ngày xem thử</button>
    </div>
    <p id="banner" class="bad" hidden></p>
  </header>
  <main>
    <section class="grid" id="channels"></section>
    <section class="card" style="margin-top:14px">
      <h2 id="loopTitle">Vòng hôm nay</h2>
      <div id="loop"></div>
    </section>
    <section style="margin-top:14px">
      <h2>Phòng ban</h2>
      <div class="rooms" id="rooms"></div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>Review Weekly</h2>
      <div id="weeklyBox" class="muted">Chưa chạy.</div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>Mail</h2>
      <div id="mailBox" class="muted">Chỉ gửi phần đăng và Review Weekly tới hòm báo cáo kênh.</div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>Nhật ký</h2>
      <div id="events"></div>
    </section>
  </main>
  <script>
    const state = { data: null, channel: "american-data-daily" };
    const $ = (id) => document.getElementById(id);
    async function api(path, body) {
      const res = await fetch(path, body ? { method:"POST", headers:{ "content-type":"application/json" }, body: JSON.stringify(body) } : {});
      state.data = await res.json();
      render();
    }
    function runOf(channelId) {
      const date = state.data.today;
      return state.data.runs[channelId + ":" + date] || { step:"idle", reports:{}, attempts:0 };
    }
    function render() {
      const data = state.data;
      $("channel").innerHTML = data.channels.map(c => '<option value="'+c.id+'">'+c.name+'</option>').join("");
      $("channel").value = state.channel;
      $("channels").innerHTML = data.channels.map(c => {
        const run = runOf(c.id);
        return '<article class="card"><h2>'+c.name+'</h2><div class="muted">'+c.handle+' · '+c.niche+'</div><p>Bước: <span class="acc">'+run.step+'</span> · lần Create: '+run.attempts+'</p></article>';
      }).join("");
      const run = runOf(state.channel);
      $("loopTitle").textContent = "Vòng hôm nay · " + data.channels.find(c => c.id === state.channel).name;
      const reports = ["create","review","compare","post"].map(role => {
        const item = run.reports[role];
        if (!item) return "<li>"+role+": chưa chạy</li>";
        return "<li><strong>"+role+"</strong> · <span class='"+(item.verdict==="pass"?"ok":"bad")+"'>"+item.verdict+"</span> · "+item.summary+"</li>";
      }).join("");
      const history = data.events.filter(e => e.channelId === state.channel).slice(0,8).map(e => "<li>"+e.step+" · "+e.message+"</li>").join("");
      $("loop").innerHTML = "<p>Trạng thái: <span class='acc'>"+run.step+"</span>"+(run.blockedReason ? " · "+run.blockedReason : "")+"</p><ul>"+reports+"</ul>"+(run.artifact ? "<p>Artifact: "+run.artifact.id+" · "+run.artifact.title+" · lần Create "+run.attempts+"</p>" : "")+"<p class='muted'>Các lần chạy gần nhất</p><ul>"+history+"</ul>";
      $("rooms").innerHTML = data.agents.filter(a => a.channelId === state.channel).map(a => {
        const item = run.reports[a.role];
        const weekly = data.weekly[a.channelId];
        const line = a.role === "review-weekly" ? (weekly ? weekly.summary : "Đang chờ việc") : (item ? item.summary : "Đang chờ việc");
        return '<article class="card"><div class="pill">'+a.room+'</div><h2>'+a.name+'</h2><p class="muted">'+a.mission+'</p><p>'+a.personality.join(", ")+'</p><p>Bản '+a.version+'</p><p>'+line+'</p></article>';
      }).join("");
      $("banner").hidden = !data.paused;
      $("banner").textContent = data.paused ? "CEO đang pause. Vòng không chạy." : "";
      const weekly = data.weekly[state.channel];
      $("weeklyBox").innerHTML = weekly ? "<p>"+weekly.summary+"</p><ul>"+weekly.nextDirection.map(x => "<li>"+x+"</li>").join("")+"</ul>" : "Chưa chạy.";
      const mails = (data.mails || []).slice(0,8);
      $("mailBox").innerHTML = mails.length ? "<ul>"+mails.map(m => "<li><span class='"+(m.ok?"ok":"bad")+"'>"+(m.ok?"đã gửi":"chưa gửi")+"</span> · "+m.kind+" · "+m.subject+" · "+m.detail+"</li>").join("")+"</ul>" : "Chưa có mail. Chỉ gửi khi Post xong hoặc Review Weekly.";
      $("events").innerHTML = "<ul>"+data.events.filter(e => e.channelId === state.channel).slice(0,12).map(e => "<li>"+e.step+" · "+e.message+"</li>").join("")+"</ul>";
      $("pause").textContent = data.paused ? "Resume" : "Pause";
    }
    $("channel").onchange = (e) => { state.channel = e.target.value; render(); };
    $("run").onclick = () => api("/api/run", { channelId: state.channel });
    $("failReview").onclick = () => api("/api/run", { channelId: state.channel, forceFail: "review" });
    $("failCompare").onclick = () => api("/api/run", { channelId: state.channel, forceFail: "compare" });
    $("weekly").onclick = () => api("/api/weekly", {});
    $("pause").onclick = () => api("/api/pause", { paused: !state.data.paused });
    $("reset").onclick = () => api("/api/reset", {});
    api("/api/state");
  </script>
</body>
</html>`;

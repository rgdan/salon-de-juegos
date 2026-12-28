(() => {
  'use strict';
  const key = 'salon-prototype-v1';
  const defaults = { lang: 'es', nick: '', points: 0, signedIn: false, sessions: [] };
  let state;
  try { state = { ...defaults, ...JSON.parse(localStorage.getItem(key) || '{}') }; }
  catch { state = { ...defaults }; }
  const t = (en, es) => state.lang === 'es' ? es : en;
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const $ = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const level = () => state.points >= 25 ? t('Advanced','Avanzado') : state.points >= 10 ? t('Intermediate','Intermedio') : t('Beginner','Principiante');
  const name = () => state.nick || t('Guest','Invitado');
  const gameName = game => game === 'memory' ? t('Color memory','Memoria de colores') : t('Connect 4','4 en línea');
  const options = ['memory:6','memory:8','connect4:sun_moon','connect4:circle_diamond'];
  const optionName = option => {
    const [game, config] = option.split(':');
    return (game === 'memory' ? t('Memory','Memoria') : gameName(game)) + ' · ' + (game === 'memory' ? t(config + ' pairs',config + ' pares') : config === 'sun_moon' ? t('Sun & moon','Sol y luna') : t('Circle & diamond','Círculo y rombo'));
  };
  const statusName = s => ({waiting:t('Waiting','En espera'), active:t('In progress','En juego'), suspended:t('Suspended','Suspendida'), finished:t('Finished','Terminada'), cancelled:t('Cancelled','Cancelada')})[s];
  const dialog = document.createElement('dialog');
  dialog.className = 'demo-dialog';
  dialog.setAttribute('aria-labelledby','demo-title');
  document.body.append(dialog);
  let lastTrigger, screen, selected, plan, mode = 'login';
  const main = $('#main');
  const menu = $('#profile-menu');
  const persist = () => { try { localStorage.setItem(key, JSON.stringify(state)); } catch {} };
  const btn = (action, label, primary=false, attrs='') => `<button type="button" data-demo="${action}" ${primary ? 'class="demo-primary"' : ''} ${attrs}>${label}</button>`;
  const actions = (...buttons) => `<div class="demo-actions">${buttons.join('')}</div>`;
  const notice = () => '<p class="demo-notice" aria-live="polite"></p><p class="demo-error" role="alert"></p>';
  const demoText = () => t('Local prototype · no real accounts or online players.','Prototipo local · sin cuentas reales ni jugadores en línea.');
  function sessionList() {
    if (!state.sessions.length) return `<p>${t('No parties yet. Host one or join using a code.','Todavía no tienes partidas. Crea una o únete con un código.')}</p>`;
    return state.sessions.map(s => `<button type="button" class="demo-session" data-demo="open" data-id="${s.code}"><span><strong>${esc(name())} · ${s.status==='waiting'?t('Waiting for player','Esperando jugador'):t('Player 2','Jugador 2')}</strong><small>${statusName(s.status)} · ${t('Round','Ronda')} ${s.current+1}/${s.plan.length} · ${s.scores.join(' : ')} · ${s.code}</small></span><span aria-hidden="true">›</span></button>`).join('');
  }
  function sync() {
    document.documentElement.lang = state.lang;
    all('[data-en][data-es]').forEach(e => { e.replaceChildren(...e.dataset[state.lang].split('<br>').flatMap((part, i) => i ? [document.createElement('br'), document.createTextNode(part)] : [document.createTextNode(part)])); });
    all('[data-points]').forEach(e => e.textContent = state.points);
    all('[data-nick]').forEach(e => e.textContent = name());
    $('#profile-trigger').setAttribute('aria-label', name() + ' · ' + t('My profile','Mi perfil'));
    all('[data-level]').forEach(e => e.textContent = level());
    all('[data-auth-label]').forEach(e => e.textContent = state.signedIn ? t('Sign out','Cerrar sesión') : t('Sign in','Iniciar sesión'));
    all('[data-session-list]').forEach(e => e.innerHTML = sessionList());
    $('#profile-trigger').hidden = !state.signedIn;
    const languageButton = $('[data-action="language"]');
    languageButton.hidden = state.signedIn;
    languageButton.textContent = t('Español','English');
    languageButton.setAttribute('aria-label', languageButton.textContent);
    persist();
  }
  function page(next, title, body) {
    const previous = screen;
    const focused = main.contains(document.activeElement) ? document.activeElement : null;
    const attributes = focused ? [...focused.attributes].filter(a=>a.name.startsWith('data-')) : [];
    screen = next;
    main.dataset.screen = next;
    main.innerHTML = body;
    document.title = title + ' · Salón de Juegos';
    sync();
    if (previous !== next) window.scrollTo(0,0);
    else if(attributes.length) { const replacement=all('button,select,input',main).find(el=>!el.disabled&&attributes.every(a=>el.getAttribute(a.name)===a.value)); replacement?.focus({preventScroll:true}); }
  }
  function show(title, body) {
    dialog.innerHTML = `<div class="demo-header"><h2 id="demo-title">${title}</h2><button type="button" class="demo-close" data-demo="close" aria-label="${t('Close','Cerrar')}">×</button></div><div class="demo-body">${body}</div>`;
    dialog.showModal();
  }
  const back = () => btn('home',t('← Back to room','← Volver al salón'));
  const title = (heading, description='') => `<div class="page-title"><h1>${heading}</h1>${description?'<p>'+description+'</p>':''}</div>`;
  const art = () => `<div class="poster-art" aria-hidden="true"><div class="poster-tokens"><i>●</i><i>◆</i></div><div class="poster-cards"><i>✳</i><i>●</i><i>●</i><i>✳</i></div></div>`;
  function home() {
    if (!state.signedIn) return auth();
    page('home',t('Game room','Salón'),`<section class="home-banner"><div><p class="small">${t('TWO PLAYERS','DOS JUGADORES')}</p><h1>${t('Game night.','Noche de juegos.')}</h1><p>${t('Invite a friend and choose what to play.','Invita a alguien y elige qué jugar.')}</p></div>${art()}</section>
      <div class="content-wrap home-layout"><section class="admission"><div class="admission-host"><h2>${t('Host a session','Crear sesión')}</h2><p>${t('Build a lineup of games and share your invitation code.','Elige los juegos y comparte el código de ingreso.')}</p>${btn('host',t('Configure session','Configurar sesión')+' ↗',true)}</div><div class="admission-join"><h2>${t('Join a session','Unirse a una sesión')}</h2><form data-form="join"><label>${t('Join code','Código de ingreso')}<input name="code" autocomplete="off" maxlength="6" pattern="[A-Za-z0-9]{6}" placeholder="DEMO24" required></label>${notice()}<button type="submit" class="demo-primary">${t('Join','Unirse')} ↗</button></form><small>${t('Try DEMO24 in this prototype.','Prueba DEMO24 en este prototipo.')}</small></div></section>
      <section class="sessions-panel"><div class="section-line"><h2>${t('My sessions','Mis sesiones')}</h2>${btn('refresh',t('Refresh','Actualizar'))}</div><div data-session-list></div></section></div>`);
  }
  function host(game) {
    if (!state.signedIn) return auth();
    if (game) plan = game === 'connect4' ? [options[2],options[0]] : [options[0],options[2]];
    if (!plan) plan = [options[0],options[2]];
    page('host',t('Configure session','Configurar sesión'),`<div class="content-wrap">${back()}${title(t('Set the table.','Prepara la mesa.'),t('Choose the games and the order you want to play.','Elige los juegos y el orden en que quieres jugar.'))}
      <form data-form="host" class="host-layout"><div class="host-rounds"><section class="setup-section"><h2>${t('Players','Jugadores')}</h2><div class="player-choice"><div class="selected-choice">${t('Two players','Dos jugadores')} <strong>1 vs 2</strong></div><button type="button" disabled>${t('Against the computer','Contra la computadora')} <small>${t('Coming soon','Próximamente')}</small></button></div></section>
      <section class="setup-section"><div class="section-line"><h2>${t('Game lineup','Orden de juego')}</h2><label class="count-picker">${t('Rounds','Rondas')}<select data-count>${Array.from({length:19},(_,i)=>i+2).map(n=>`<option value="${n}" ${n===plan.length?'selected':''}>${n}</option>`).join('')}</select></label></div><p>${t('Each round can have its own game and settings (2–20 rounds).','Cada ronda puede tener su propio juego y configuración (2–20 rondas).')}</p>
      <ol class="lineup">${plan.map((item,i)=>{const [kind,config]=item.split(':');return `<li class="round-card ${kind}"><div class="round-number">${String(i+1).padStart(2,'0')}</div><div class="round-config"><label>${t('Game','Juego')}<select data-kind="${i}"><option value="memory" ${kind==='memory'?'selected':''}>${gameName('memory')}</option><option value="connect4" ${kind==='connect4'?'selected':''}>${gameName('connect4')}</option></select></label><label>${kind==='memory'?t('Number of pairs','Cantidad de pares'):t('Token style','Estilo de fichas')}<select data-round="${i}">${options.filter(o=>o.startsWith(kind+':')).map(o=>`<option value="${o}" ${o===item?'selected':''}>${optionName(o).split(' · ')[1]}</option>`).join('')}</select></label><button type="button" disabled class="future-size">${kind==='memory'?t('Custom board size','Tamaño personalizado'):t('Connect N · custom board','Conecta N · tablero personalizado')} <small>${t('Soon','Próximamente')}</small></button></div><div class="round-tools">${btn('up','↑',false,`data-index="${i}" aria-label="${t('Move up','Subir')} ${i+1}" ${i===0?'disabled':''}`)}${btn('down','↓',false,`data-index="${i}" aria-label="${t('Move down','Bajar')} ${i+1}" ${i===plan.length-1?'disabled':''}`)}${btn('remove','×',false,`data-index="${i}" aria-label="${t('Remove round','Eliminar ronda')} ${i+1}" ${plan.length===2?'disabled':''}`)}</div></li>`}).join('')}</ol>${btn('add',t('+ Add round','+ Añadir ronda'),false,plan.length===20?'disabled':'')}</section></div>
      <aside class="setup-summary"><p class="small">${t('SESSION SUMMARY','RESUMEN DE SESIÓN')}</p><h2>${plan.length} ${t('rounds','rondas')}</h2><ol>${plan.map(o=>`<li>${optionName(o)}</li>`).join('')}</ol><button class="demo-primary" type="submit">${t('Create session','Crear sesión')} ↗</button><p>${t('You’ll receive a code to invite your friend.','Recibirás un código para invitar a tu compañero.')}</p></aside></form></div>`);
  }
  function auth() {
    if(state.signedIn) return home();
    const register = mode === 'register';
    page('auth',register?t('Create account','Crear cuenta'):t('Sign in','Iniciar sesión'),`<div class="login-layout"><section class="login-poster"><p class="small">SALÓN DE JUEGOS</p><h1>${t('Make your move.','Haz tu jugada.')}</h1>${art()}<span class="poster-caption">${t('COLOR MEMORY / CONNECT 4','MEMORIA DE COLORES / 4 EN LÍNEA')}</span></section><section class="login-form"><div class="login-inner"><p class="small">${t('PLAYER ACCESS','ACCESO DE JUGADORES')}</p><h2>${register?t('Create account','Crear cuenta'):t('Sign in','Iniciar sesión')}</h2><p>${t('Sign in to create sessions, play and keep your points.','Inicia sesión para crear sesiones, jugar y guardar tus puntos.')}</p><form data-form="auth"><label>${t('Email address','Correo electrónico')}<input type="email" name="email" autocomplete="email" placeholder="player@example.com" required></label><label>${t('Password','Contraseña')}<input type="password" name="password" autocomplete="${register?'new-password':'current-password'}" minlength="6" required></label>${notice()}<button class="demo-primary" type="submit">${register?t('Create demo account','Crear cuenta de prueba'):t('Sign in','Iniciar sesión')} ↗</button></form>${btn('authmode',register?t('Already have an account? Sign in','¿Ya tienes cuenta? Inicia sesión'):t('Create an account','Crear una cuenta'))}<small>${t('Prototype: use any email and a password of 6+ characters.','Prototipo: usa cualquier correo y una contraseña de 6 caracteres o más.')}</small></div></section></div>`);
  }
  function profile() {
    if (!state.signedIn) return;
    menu.innerHTML = `<div class="demo-body"><div class="section-line"><h2 id="profile-title">${t('My profile','Mi perfil')}</h2><button type="button" data-demo="close-profile" aria-label="${t('Close','Cerrar')}">×</button></div><div class="profile-stats"><div><small>${t('Points','Puntos')}</small><strong>${state.points}</strong></div><div><small>${t('Level','Nivel')} <span class="level-help"><button type="button" aria-label="${t('Level ranges','Rangos de nivel')}" aria-describedby="level-tip">?</button><span id="level-tip" role="tooltip">${t('Beginner: 0–9 points · Intermediate: 10–24 · Advanced: 25+','Principiante: 0–9 puntos · Intermedio: 10–24 · Avanzado: 25 o más')}</span></span></small><strong>${level()}</strong></div></div><form data-form="profile"><label>${t('Nickname','Apodo')}<input name="nick" value="${esc(state.nick)}" maxlength="30" required autocomplete="nickname"></label><label>${t('Language','Idioma')}<select name="lang"><option value="en" ${state.lang==='en'?'selected':''}>English</option><option value="es" ${state.lang==='es'?'selected':''}>Español</option></select></label>${notice()}<button type="submit" class="demo-primary">${t('Save profile','Guardar perfil')}</button></form>${btn('signout',t('Sign out','Cerrar sesión'))}</div>`;
    if (!menu.matches(':popover-open')) menu.showPopover();
  }
  menu.addEventListener('toggle',()=>$('#profile-trigger').setAttribute('aria-expanded',String(menu.matches(':popover-open'))));
  function newSession(code, partyPlan, status='waiting') {
    const s = {code, plan:[...partyPlan], current:0, scores:[0,0], status, board:null, result:null};
    state.sessions.unshift(s); selected=s;
    if(status==='active') startRound(s);
    sync(); renderSession();
  }
  function startRound(s) {
    const [game,config] = s.plan[s.current].split(':');
    s.result=null;
    if(game==='connect4') s.board={game,config,turn:0,grid:Array.from({length:6},()=>Array(7).fill(null))};
    else {
      const cards=Array.from({length:Number(config)*2},(_,i)=>i%Number(config));
      for(let i=cards.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[cards[i],cards[j]]=[cards[j],cards[i]];}
      s.board={game,config,turn:0,cards,matched:Array(cards.length).fill(null),revealed:[]};
    }
  }
  function finish(winner) {
    const s=selected, points=winner===null?[1,1]:winner===0?[3,0]:[0,3];
    s.result={winner,points}; s.scores=s.scores.map((v,i)=>v+points[i]); state.points+=points[0];
    if(s.current===s.plan.length-1) s.status='finished';
  }
  const glyphs=['●','◆','▲','■','✿','✦','⬟','✚'];
  const colors=['#c8423d','#3478a7','#bf8d21','#3a8a58','#9256aa','#d07838','#2c8b8a','#a74f7a'];
  function renderGame(b, disabled) {
    if(b.game==='connect4') {
      const tokens=b.config==='sun_moon'?['☀','☾']:['●','◆'];
      return `<div class="demo-drop">${b.grid[0].map((v,c)=>btn('drop','↓',false,`data-index="${c}" aria-label="${t('Drop in column','Soltar en columna')} ${c+1}, ${b.grid.filter(r=>r[c]!==null).length}/6" ${disabled||v!==null?'disabled':''}`)).join('')}</div><div class="demo-game-board" role="img" aria-label="${t('Connect 4 board','Tablero de 4 en línea')}" >${b.grid.flat().map(v=>`<span class="demo-cell ${v===null?'':'seat'+v}" aria-hidden="true">${v===null?'':tokens[v]}</span>`).join('')}</div><p class="demo-meta">${t('Player 1','Jugador 1')} ${tokens[0]} · ${t('Player 2','Jugador 2')} ${tokens[1]}</p>`;
    }
    return `<div class="demo-memory">${b.cards.map((v,i)=>{const visible=b.revealed.includes(i)||b.matched[i]!==null;return `<button class="demo-card ${visible?'revealed':''} ${b.matched[i]!==null?'matched':''}" style="--card-color:${colors[v]}" type="button" data-demo="reveal" data-index="${i}" aria-label="${t('Card','Carta')} ${i+1}${visible?' '+glyphs[v]:''}" ${disabled||visible||b.revealed.length===2?'disabled':''}>${visible?glyphs[v]:'?'}</button>`;}).join('')}</div><p>${t('Pairs found','Pares encontrados')}: ${[0,1].map(seat=>b.matched.filter(v=>v===seat).length/2).join(' : ')}</p>${b.revealed.length===2&&!disabled?'<p>'+t('No match. The next player hides the cards.','No coinciden. El siguiente jugador oculta las cartas.')+'</p>'+btn('hide',t('Hide cards','Ocultar cartas'),true):''}`;
  }
  function renderSession() {
    const s=selected, b=s.board, disabled=s.status!=='active'||!!s.result;
    const code=`<div class="code-panel"><small>${t('Join code','Código de ingreso')}</small><strong>${s.code}</strong>${btn('copy',t('Copy code','Copiar código'))}${notice()}</div>`;
    const scoreboard=`<div class="match-score">${[0,1].map(i=>`<div class="match-player ${!disabled&&b?.turn===i?'current':''}"><span class="player-token seat${i}" aria-hidden="true">${b?.game==='connect4'?(b.config==='sun_moon'?['☀','☾'][i]:['●','◆'][i]):i+1}</span><div><strong>${i===0?esc(name()):s.status==='waiting'?t('Waiting for player','Esperando jugador'):t('Player 2','Jugador 2')}</strong><small>${i===0?t('You','Tú'):t('Opponent','Oponente')}</small></div><strong class="score-number">${s.scores[i]}</strong></div>`).join('')}</div>`;
    let result='';
    if(s.result){
      result=`<div class="result-panel"><h2>${s.result.winner===null?t('Round drawn','Ronda empatada'):s.result.winner===0?t('You won the round','Ganaste la ronda'):t('Player 2 won the round','Jugador 2 ganó la ronda')}</h2><p>${t('Round points','Puntos de la ronda')}: ${s.result.points.join(' : ')} · ${t('Your XP','Tu experiencia')}: ${state.points} · ${level()}</p>${s.status==='active'?btn('next',t('Next round','Siguiente ronda')+' · '+optionName(s.plan[s.current+1]),true):''}</div>`;
    }
    if(s.status==='finished')result+=`<div class="result-panel"><h2>${s.scores[0]===s.scores[1]?t('Session drawn','Sesión empatada'):s.scores[0]>s.scores[1]?t('You won the session','Ganaste la sesión'):t('Player 2 won the session','Jugador 2 ganó la sesión')}</h2></div>`;
    const controls=[];
    if(s.status==='active')controls.push(btn('suspend',t('Suspend','Suspender')));
    if(s.status==='suspended')controls.push(btn('resume',t('Resume','Reanudar'),true));
    if(['active','suspended','waiting'].includes(s.status))controls.push(btn('cancel',t('Cancel session','Cancelar sesión')));
    page('session',b?gameName(b.game):t('Session','Sesión'),`<div class="content-wrap">${back()}<div class="match-heading"><div>${title(b?gameName(b.game):t('Waiting room','Sala de espera'),t('Round','Ronda')+' '+(s.current+1)+' / '+s.plan.length+' · '+statusName(s.status))}</div>${code}</div><div class="match-layout"><section class="match-stage"><div class="mobile-score">${scoreboard}</div><div class="section-line"><h2>${b?optionName(s.plan[s.current]):t('Invite your opponent','Invita a tu oponente')}</h2><span class="status-pill" role="status">${s.status==='active'&&!s.result?(b.turn===0?t('Your turn','Tu turno'):t('Player 2’s turn','Turno del jugador 2')):statusName(s.status)}</span></div>${s.status==='waiting'? `<div class="waiting-stage">${art()}<h2>${t('The table is ready.','La mesa está lista.')}</h2><p>${t('Share your code and wait for the second player.','Comparte el código y espera al segundo jugador.')}</p>${btn('start',t('Start with demo player','Empezar con jugador de prueba'),true)}</div>`:b&&s.status!=='cancelled'?renderGame(b,disabled):`<div class="waiting-stage"><h2>${statusName(s.status)}</h2></div>`}${result}</section><aside class="match-sidebar"><h2>${t('Scoreboard','Marcador')}</h2>${scoreboard}<div class="section-line"><h3>${t('Session progress','Progreso de sesión')}</h3><span>${s.current+1}/${s.plan.length}</span></div><div class="demo-progress">${s.plan.map((_,i)=>`<span class="${i<s.current||(i===s.current&&s.result)?'done':''}"></span>`).join('')}</div><ol class="match-lineup">${s.plan.map((o,i)=>`<li class="${i===s.current?'current':''}">${optionName(o)}</li>`).join('')}</ol>${actions(...controls)}</aside></div></div>`);
  }
  function openAction(action, trigger) {
    if(action==='language'){state.lang=state.lang==='en'?'es':'en';renderCurrent();return;}
    if(!state.signedIn){auth();return;}
    if(action==='home') home();
    else if(action==='host'){plan=null;host(trigger?.dataset.game||'');}
    else if(action==='profile'){if(menu.matches(':popover-open'))menu.hidePopover();else profile();}
  }
  function renderCurrent(){if(screen==='host')host();else if(screen==='session')renderSession();else if(state.signedIn)home();else auth();}
  document.addEventListener('click', e=>{
    const action=e.target.closest('[data-action]');
    if(action) { e.preventDefault();openAction(action.dataset.action,action);return; }
    const button=e.target.closest('[data-demo]');
    if(!button||button.disabled)return;
    const type=button.dataset.demo, i=Number(button.dataset.index), s=selected, b=s?.board;
    if(type==='close') dialog.close();
    else if(type==='home')home();
    else if(type==='close-profile')menu.hidePopover();
    else if(['host','auth'].includes(type)) openAction(type,button);
    else if(type==='authmode'){mode=mode==='login'?'register':'login';auth();}
    else if(type==='signout'){state.signedIn=false;menu.hidePopover();mode='login';auth();}
    else if(type==='refresh'){home();}
    else if(type==='open'){selected=state.sessions.find(p=>p.code===button.dataset.id);if(selected){if(!dialog.open)lastTrigger=button;renderSession();}}
    else if(['up','down','remove','add'].includes(type)){
      if(type==='add'&&plan.length<20)plan.push(options[0]);
      if(type==='remove'&&plan.length>2)plan.splice(i,1);
      if(type==='up'&&i>0)[plan[i-1],plan[i]]=[plan[i],plan[i-1]];
      if(type==='down'&&i<plan.length-1)[plan[i+1],plan[i]]=[plan[i],plan[i+1]];
      host();
    } else if(type==='copy'){
      const feedback=$('.demo-notice',main);
      if(navigator.clipboard) navigator.clipboard.writeText(s.code).then(()=>feedback.textContent=t('Code copied.','Código copiado.')).catch(()=>feedback.textContent=t('Select and copy the code above.','Selecciona y copia el código de arriba.'));
      else $('.demo-notice',main).textContent=t('Select and copy the code above.','Selecciona y copia el código de arriba.');
    } else if(type==='start'){s.status='active';startRound(s);renderSession();}
    else if(type==='suspend'){s.status='suspended';renderSession();}
    else if(type==='resume'){s.status='active';renderSession();}
    else if(type==='next'&&s.result&&s.current<s.plan.length-1){s.current++;startRound(s);renderSession();}
    else if(type==='cancel'){show(t('Cancel this party?','¿Cancelar esta partida?'),`<p>${t('You cannot resume a cancelled party. Points already earned are kept.','No puedes retomar una partida cancelada. Conservas los puntos ganados.')}</p>${actions(btn('keep',t('Keep party','Conservar partida')),btn('confirmcancel',t('Cancel party','Cancelar partida'),true))}`);}
    else if(type==='keep')dialog.close();
    else if(type==='confirmcancel'){dialog.close();s.status='cancelled';renderSession();}
    else if(type==='drop'&&s.status==='active'&&!s.result&&b.game==='connect4'){
      const row=b.grid.findLastIndex(r=>r[i]===null);
      if(row<0)return;
      const seat=b.turn;b.grid[row][i]=seat;
      const won=[[1,0],[0,1],[1,1],[1,-1]].some(([dr,dc])=>{
        let count=1;
        for(const sign of [-1,1]){let r=row+dr*sign,c=i+dc*sign;while(b.grid[r]?.[c]===seat){count++;r+=dr*sign;c+=dc*sign;}}
        return count>=4;
      });
      if(won)finish(seat);else if(b.grid[0].every(v=>v!==null))finish(null);else b.turn=1-seat;
      renderSession();
    } else if(type==='reveal'&&s.status==='active'&&!s.result&&b.game==='memory'&&b.revealed.length<2&&b.matched[i]===null&&!b.revealed.includes(i)){
      b.revealed.push(i);
      if(b.revealed.length===2){const [a,c]=b.revealed;if(b.cards[a]===b.cards[c]){b.matched[a]=b.matched[c]=b.turn;b.revealed=[];if(b.matched.every(v=>v!==null)){const n=b.matched.filter(v=>v===0).length;finish(n===b.cards.length/2?null:n>b.cards.length/2?0:1);}}else b.turn=1-b.turn;}
      renderSession();
    } else if(type==='hide'&&b?.revealed.length===2){b.revealed=[];renderSession();}
  });
  document.addEventListener('change',e=>{
    const el=e.target;
    if(el.matches('[data-round]')){plan[Number(el.dataset.round)]=el.value;host();}
    if(el.matches('[data-kind]')){plan[Number(el.dataset.kind)]=el.value==='memory'?options[0]:options[2];host();}
    if(el.matches('[data-count]')){const n=Number(el.value);plan=Array.from({length:n},(_,i)=>plan[i]||options[0]);host();}
  });
  document.addEventListener('submit',e=>{
    const form=e.target;
    if(!form.dataset.form)return;
    e.preventDefault();
    const data=new FormData(form), error=$('.demo-error',form);
    if(form.dataset.form==='host'){
      let code;do {code=Array.from({length:6},()=> 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'[Math.floor(Math.random()*'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'.length)]).join('');} while (state.sessions.some(s=>s.code===code));
      newSession(code,plan);
    }else if(form.dataset.form==='join'){
      const code=String(data.get('code')).trim().toUpperCase(), existing=state.sessions.find(s=>s.code===code);
      if(existing?.status==='waiting'){selected=existing;existing.status='active';startRound(existing);renderSession();}
      else if(existing){error.textContent=t('This party is closed to new players.','Esta partida no admite nuevos jugadores.');}
      else if(code==='DEMO24')newSession(code,[options[2],options[0]],'active');
      else error.textContent=t('No party matches that code.','No hay una partida con ese código.');
    }else if(form.dataset.form==='profile'){
      const nick=String(data.get('nick')).trim();if(!nick){error.textContent=t('Enter a nickname.','Introduce un apodo.');return;}
      state.nick=nick;state.lang=data.get('lang');renderCurrent();profile();$('.demo-notice',menu).textContent=t('Profile saved.','Perfil guardado.');
    }else if(form.dataset.form==='auth'){
      if(mode==='register'){mode='login';auth();$('.demo-notice',main).textContent=t('Demo account created. In the real app, check your email to confirm your account before signing in.','Cuenta de prueba creada. En la app real, confirma tu cuenta por correo antes de iniciar sesión.');return;}
      state.signedIn=true;if(!state.nick)state.nick=String(data.get('email')).split('@')[0].slice(0,30);home();
    }
  });
  if(state.signedIn)home();else auth();
})();

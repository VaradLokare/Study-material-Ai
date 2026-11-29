import { useEffect, useState } from 'react';
import { NavLink, Route, Routes, useLocation } from 'react-router-dom';
import { Activity, ArrowDownRight, ArrowRight, Atom, BookOpen, BookOpenCheck, Brain, CalendarDays, Check, ChevronDown, CircleHelp, Clock3, Dna, FlaskConical, GraduationCap, Heart, LayoutDashboard, Menu, Microscope, MoreHorizontal, NotebookPen, Play, Plus, Search as SearchIcon, Settings, Sparkles, Target, TimerReset, X } from 'lucide-react';
import Discovery from './Discovery';
import { LearningSessionProvider, useLearningSession } from './session';
import { SessionPlanner, SessionProgress, SessionSettings } from './SessionTools';

const nav = [
  { title: 'Study space', items: [{ label: 'Dashboard', path: '/', icon: LayoutDashboard }, { label: 'Discover & Learn', path: '/discover', icon: SearchIcon }, { label: 'Microbiology Hub', path: '/microbiology', icon: Microscope }, { label: 'Government Exams', path: '/exams', icon: GraduationCap }, { label: 'AI Study Companion', path: '/companion', icon: Sparkles }] },
  { title: 'Your toolkit', items: [{ label: 'My Notes', path: '/notes', icon: NotebookPen }, { label: 'Study Planner', path: '/planner', icon: CalendarDays }, { label: 'Quizzes & Practice', path: '/practice', icon: Brain }, { label: 'Flashcards', path: '/flashcards', icon: BookOpenCheck }, { label: 'Progress & Analytics', path: '/progress', icon: Activity }] },
];

const pepTalks = [
  'Your notes have been sitting there looking nervous. Go show them who’s boss.',
  'Future you is already grateful. Current you just has to open the book. Rude, but fair.',
  'One page at a time. Even the biggest syllabus is just a very confident pile of paper.',
  'Your brain called. It wants new facts and maybe a snack after this chapter.',
  'You don’t need to feel ready. You need a pen, a page, and the audacity to begin.',
  'Bacteria reproduce fast. Your knowledge can grow too—minus the lab contamination.',
  'You are one focused sprint away from being mildly intimidating at revision.',
  'Open the book before your procrastination invents a completely new hobby.',
  'Small progress still counts. Even a tiny win deserves a microscopic high-five.',
  'Love note from Varad: I am proud of you before the first page and after the last one, Samruddhi. ♡',
  'Varad says: one clever girl, one chapter, and a syllabus that picked the wrong day to challenge you.',
  'A tiny romantic intermission: imagine Varad bringing chai while you make that topic look easy. ♡',
  'Your future is lucky, Samruddhi. Varad is cheering, and your notes are finally getting attention.',
];

function App() { return <LearningSessionProvider><AppShell/></LearningSessionProvider>; }

function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const formattedDate = new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric' }).format(new Date());
  useEffect(() => { setMobileOpen(false); }, [location.pathname]);
  return <div className="app-shell">
    <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="brand"><span className="brand-mark"><Heart size={17} fill="currentColor" /></span><span>samruddhi<span className="brand-ai">.ai</span></span><button className="icon-btn close-mobile" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X size={19}/></button></div>
      <div className="profile-mini"><div className="avatar">S</div><div><strong>Samruddhi</strong><span>A little study session</span></div><ChevronDown size={15} className="profile-chevron" /></div>
      <nav aria-label="Main navigation">{nav.map(group => <div className="nav-group" key={group.title}><p className="nav-title">{group.title}</p>{group.items.map(item => <NavLink end={item.path === '/'} to={item.path} key={item.path} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><item.icon size={17}/><span>{item.label}</span>{item.path === '/companion' && <span className="nav-new">AI</span>}</NavLink>)}</div>)}</nav>
      <div className="sidebar-bottom"><div className="sidebar-note"><Sparkles size={17}/><strong>Little by little</strong><p>Small steps count. Even the “I opened my book” kind.</p></div><NavLink to="/settings" className="nav-link settings-link"><Settings size={17}/><span>Study settings</span></NavLink></div>
    </aside>
    {mobileOpen && <button aria-label="Close menu" className="scrim" onClick={() => setMobileOpen(false)} />}
    <section className="main-area"><header className="topbar"><button className="icon-btn menu-btn" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={21}/></button><div className="breadcrumbs">Your space <span>/</span> <strong>{nav.flatMap(n => n.items).find(i => i.path === location.pathname)?.label ?? (location.pathname === '/settings' ? 'Study settings' : 'Study space')}</strong></div><div className="top-right"><span className="today-label">{formattedDate}</span><span className="help-button" aria-hidden="true"><CircleHelp size={18}/></span><div className="avatar avatar-small">S</div></div></header>
      <main className="page-content"><Routes><Route path="/" element={<DashboardPage/>}/><Route path="/discover" element={<Discovery/>}/><Route path="/microbiology" element={<HubPage kind="micro"/>}/><Route path="/exams" element={<HubPage kind="exam"/>}/><Route path="/companion" element={<Discovery initialTab="overview" openBuddy/>}/><Route path="/notes" element={<Discovery initialTab="notes"/>}/><Route path="/planner" element={<SessionPlanner/>}/><Route path="/practice" element={<Discovery initialTab="practice"/>}/><Route path="/flashcards" element={<Discovery initialTab="interactive"/>}/><Route path="/progress" element={<SessionProgress/>}/><Route path="/settings" element={<SessionSettings/>}/><Route path="*" element={<NotFound title="Page not found" icon={<CircleHelp/>} description="This page has wandered off. Head back to the dashboard to find your study space."/>}/></Routes></main>
    </section>
  </div>;
}

function DashboardPage() {
  const { session, toggleTask, toggleTimer, resetTimer } = useLearningSession();
  const [quote, setQuote] = useState(pepTalks[0]);
  const newQuote = () => { let q = quote; while (q === quote) q = pepTalks[Math.floor(Math.random() * pepTalks.length)]; setQuote(q); };
  const time = `${String(Math.floor(session.remainingSeconds / 60)).padStart(2, '0')}:${String(session.remainingSeconds % 60).padStart(2, '0')}`;
  const minutes = session.focusMinutes;
  return <>
    <div className="welcome-row"><div><div className="eyebrow">YOUR STUDY SPACE <span>✦</span></div><h1>Welcome back, Samruddhi <span className="greeting-heart">♡</span></h1><p className="welcome-sub">A little world of learning, with love from Varad.</p></div><div className="date-chip"><CalendarDays size={15}/> {new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric' }).format(new Date())}</div></div>
    <section className="overview-grid"><article className="overview-card today-card"><div className="card-heading"><span className="card-icon pink"><Clock3 size={18}/></span><span className="card-kicker">FOCUS TIME · THIS SESSION</span><MoreHorizontal size={18} className="more-icon"/></div><div className="metric">{Math.floor(minutes / 60)}<small>h</small> {minutes % 60}<small>m</small></div><div className="metric-caption">Every focused minute counts <span>✦</span></div><div className="progress-track"><i style={{ width: `${Math.min(100, minutes / 60 * 100)}%` }}/></div><div className="progress-foot"><span>Session goal · 1 hour</span><strong>{Math.min(100, Math.round(minutes / 60 * 100))}%</strong></div></article>
      <article className="overview-card"><div className="card-heading"><span className="card-icon lavender"><Microscope size={18}/></span><span className="card-kicker">YOUR CURRENT TOPIC</span><span className="status-pill">{session.activeSearch ? 'In session' : 'Ready'}</span></div><h3 className="subject-name">{session.activeSearch?.query || 'Curiosity starts anywhere'}</h3><p className="muted small-copy">{session.activeSearch ? `${session.activeSearch.results.length} source(s) ready to explore` : 'Search a concept and build your own study path.'}</p><div className="progress-track"><i className="lavender-fill" style={{ width: session.activeSearch ? '100%' : '0%' }}/></div><div className="progress-foot"><span>Active study space</span><strong>{session.activeSearch ? 'Open' : 'Start'}</strong></div><NavLink to="/discover" className="text-link">{session.activeSearch ? 'Continue learning' : 'Choose a topic'} <ArrowRight size={14}/></NavLink></article>
      <article className="overview-card"><div className="card-heading"><span className="card-icon gold"><GraduationCap size={18}/></span><span className="card-kicker">EXAM PREP</span><span className="status-pill muted-pill">Your choice</span></div><h3 className="subject-name">One small step at a time</h3><p className="muted small-copy">Choose your exam only when you’re ready.</p><div className="exam-chips"><span>UPSC</span><span>MPSC</span><span>SSC</span><span>Banking</span></div><NavLink to="/exams" className="text-link">Explore exam topics <ArrowRight size={14}/></NavLink></article></section>
    <section className="content-grid"><div className="left-column"><article className="panel tasks-panel"><div className="panel-head"><div><div className="eyebrow">A GENTLE PLAN</div><h2>Today's study steps</h2></div><NavLink className="subtle-btn" to="/planner"><Plus size={15}/> Add a step</NavLink></div><p className="muted small-copy tasks-help">Just for this visit. No heroic all-nighter required.</p><div className="task-list">{session.tasks.length ? session.tasks.map(task => <button className={`task-row ${task.done ? 'task-done' : ''}`} key={task.id} onClick={() => toggleTask(task.id)}><span className="check-circle">{task.done && <Check size={13}/>}</span><span className="task-text"><strong>{task.title}</strong><small>{task.minutes} min · session plan</small></span><span className="task-time">{task.done ? 'Done' : 'Today'}</span></button>) : <p className="muted small-copy">Your plan is a blank page. Add a task or start with one curious search.</p>}</div><NavLink className="view-all" to="/planner">Open study planner <ArrowRight size={15}/></NavLink></article>
      <article className="panel continue-panel"><div className="panel-head"><div><div className="eyebrow">PICK UP THE THREAD</div><h2>{session.activeSearch ? 'Continue learning' : 'Start your learning path'}</h2></div><span className="icon-btn small-icon" aria-hidden="true"><MoreHorizontal size={19}/></span></div><div className="learning-card"><div className="learning-illustration"><Dna size={34}/><span>✦</span></div><div className="learning-content"><span className="learning-tag">{session.activeSearch ? 'ACTIVE SESSION' : 'YOUR FIRST DISCOVERY'}</span><h3>{session.activeSearch?.query || 'Choose any topic you love'}</h3><p>{session.activeSearch ? 'Your current source cards, notes, quiz and Study Buddy are ready.' : 'Bacteria, exam prep, human physiology, or the tiny mystery in your lecture notes.'}</p><NavLink to="/discover" className="continue-link">{session.activeSearch ? 'Return to your sources' : 'Search a topic'} <ArrowRight size={14}/></NavLink></div><ArrowDownRight className="learning-arrow" size={18}/></div></article></div>
      <div className="right-column"><article className="pep-card"><div className="pep-orb"><Sparkles size={19}/></div><div className="eyebrow">A NOTE FROM YOUR STUDY SIDEKICK</div><blockquote key={quote}>{quote}</blockquote><div className="pep-footer"><span>Kind motivation, gentle chaos.</span><button onClick={newQuote} aria-label="Get another pep talk"><ArrowRight size={16}/></button></div></article>
        <article className="panel focus-panel"><div className="panel-head"><div><div className="eyebrow">A LITTLE FOCUS</div><h2>Study sprint</h2></div><span className="timer-badge"><TimerReset size={14}/> {session.focusLength} min</span></div><p className="muted small-copy">One task. One tab. You’ve survived longer group chats.</p><div className={`timer-display ${session.timerRunning ? 'timer-running' : ''}`} aria-live="polite">{time}</div><div className="timer-actions"><button className="start-btn" onClick={toggleTimer}><Play size={14} fill="currentColor"/>{session.timerRunning ? 'Pause sprint' : session.remainingSeconds === session.focusLength * 60 ? 'Start studying' : session.remainingSeconds === 0 ? 'Start again' : 'Resume sprint'}</button><button className="icon-btn reset-btn" onClick={resetTimer} aria-label="Reset timer"><TimerReset size={17}/></button></div>{session.remainingSeconds === 0 && <p className="timer-complete">Sprint complete! Tiny victory parade, please. 🎉 Your focus time is added to this session.</p>}</article>
        <article className="weekly-card"><div className="weekly-top"><div><div className="eyebrow">YOUR STUDY SESSION</div><h2>{session.topics.length} <span>topics explored</span></h2></div><span className="weekly-icon"><Activity size={17}/></span></div><div className="overview-counts"><span><BookOpen size={15}/> Quizzes finished <b>{session.quizRuns}</b></span><span><Check size={15}/> Correct answers <b>{session.quizCorrect}/{session.quizQuestions}</b></span><span><GraduationCap size={15}/> Study steps finished <b>{session.tasks.filter(t => t.done).length}</b></span></div><p className="muted chart-note">This is temporary session progress. It clears when you close or refresh the site.</p></article></div></section>
    <footer className="page-footer">Made with love by Varad, for Samruddhi <Heart size={13} fill="currentColor"/></footer>
  </>;
}
function HubPage({ kind }: { kind: 'micro' | 'exam' }) {
  const micro = kind === 'micro';
  const topics = micro ? [
    { icon: <Atom/>, title: 'Microbial diversity', detail: 'Explore the invisible variety of microbial life.', topic: 'Microbial diversity', subject: 'microbiology' as const },
    { icon: <FlaskConical/>, title: 'Bacteriology', detail: 'Meet bacteria, from cell structure to survival.', topic: 'Bacteriology', subject: 'microbiology' as const },
    { icon: <Dna/>, title: 'Virology & genetics', detail: 'Understand viruses and microbial DNA.', topic: 'Virology and microbial genetics', subject: 'microbiology' as const },
    { icon: <Heart/>, title: 'Immunology', detail: 'Learn how the body responds and remembers.', topic: 'Immunology', subject: 'microbiology' as const },
  ] : [
    { icon: <GraduationCap/>, title: 'UPSC', detail: 'Start with polity, history, economy, or a current affairs theme.', topic: 'Indian polity', subject: 'government_exam' as const, exam: 'UPSC' },
    { icon: <BookOpen/>, title: 'MPSC & state exams', detail: 'Begin with Maharashtra history, geography, or state polity.', topic: 'Maharashtra history', subject: 'government_exam' as const, exam: 'MPSC' },
    { icon: <Target/>, title: 'SSC & Railway', detail: 'Practise a topic such as quantitative aptitude.', topic: 'Quantitative aptitude', subject: 'government_exam' as const, exam: 'SSC' },
    { icon: <Activity/>, title: 'Banking exams', detail: 'Explore reasoning, banking awareness, or numerical ability.', topic: 'Banking awareness', subject: 'government_exam' as const, exam: 'Banking' },
  ];
  return <><div className="eyebrow">YOUR LEARNING HUB</div><h1 className="subpage-title">{micro ? 'Microbiology, made approachable.' : 'Big goals, one study session at a time.'}</h1><p className="subpage-lead">{micro ? 'Pick a concept to search. We’ll gather the live sources and make a study path with you.' : 'Choose an exam and a topic to search. Nothing is assumed, and you can change your path whenever you like.'}</p><div className="hub-banner"><span className="hub-banner-icon">{micro ? <Microscope/> : <GraduationCap/>}</span><div><strong>{micro ? 'A whole world, too small to see.' : 'Your next chapter is yours to choose.'}</strong><p>{micro ? 'Choose one of these topics, or search for anything else.' : 'Search results stay connected to the exam you select.'}</p></div><NavLink className="text-link" to="/discover">Search anything <ArrowRight size={14}/></NavLink></div><div className="hub-grid">{topics.map(item => <NavLink className="hub-tile hub-topic-link" key={item.title} to="/discover" state={{ topic: item.topic, subject: item.subject, exam: 'exam' in item ? item.exam : undefined }}><span className="hub-tile-icon">{item.icon}</span><h3>{item.title}</h3><p>{item.detail}</p><span className="coming-tag">Search this topic <ArrowRight size={13}/></span></NavLink>)}</div><div className="setup-note"><Sparkles size={17}/><span>{micro ? 'Study one concept, practise it, then come back for the next.' : 'Choose your examination topic first to keep the resource search focused.'}</span></div></>;
}function NotFound({ title, description, icon }: { title: string; description: string; icon: React.ReactNode }) { return <div className="placeholder-page"><span className="placeholder-icon">{icon}</span><div className="eyebrow">PAGE NOT FOUND</div><h1 className="subpage-title">{title}</h1><p className="subpage-lead">{description}</p><NavLink className="back-home" to="/"><ArrowRight size={15}/> Back to your dashboard</NavLink></div>; }

export default App;





import { createContext, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';

export type SessionTask = { id: string; title: string; minutes: number; done: boolean };
export type SessionSearch = { search_id: string; query: string; subject?: 'microbiology' | 'government_exam' | 'general'; exam?: string | null; results: { id: string; source: string; retrieved_at?: string }[] };
export type SessionChatMessage = { role: 'user' | 'assistant'; content: string; citations?: { id: string; title: string; url: string; source: string }[] };
type LearningSession = {
  activeSearch: SessionSearch | null;
  searchCount: number;
  topics: string[];
  tasks: SessionTask[];
  focusMinutes: number;
  quizRuns: number;
  quizQuestions: number;
  quizCorrect: number;
  completedLessons: number;
  completedLessonIds: string[];
  focusLength: number;
  studyMaterial: unknown | null;
  chatTurns: SessionChatMessage[];
  remainingSeconds: number;
  timerRunning: boolean;
};
type SessionActions = {
  session: LearningSession;
  setActiveSearch: (search: SessionSearch | null) => void;
  recordSearch: (topic: string, search: SessionSearch) => void;
  addTask: (title: string, minutes: number) => void;
  toggleTask: (id: string) => void;
  recordFocus: (minutes: number) => void;
  recordQuiz: (correct: number, total: number) => void;
  recordLesson: () => void;
  toggleLesson: (id: string) => void;
  setFocusLength: (minutes: number) => void;
  setStudyMaterial: (material: unknown | null) => void;
  setChatTurns: (messages: SessionChatMessage[]) => void;
  toggleTimer: () => void;
  resetTimer: () => void;
};
const SessionContext = createContext<SessionActions | null>(null);
const initial: LearningSession = { activeSearch: null, searchCount: 0, topics: [], tasks: [], focusMinutes: 0, quizRuns: 0, quizQuestions: 0, quizCorrect: 0, completedLessons: 0, completedLessonIds: [], focusLength: 25, studyMaterial: null, chatTurns: [], remainingSeconds: 25 * 60, timerRunning: false };

export function LearningSessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState(initial);
  useEffect(() => {
    if (!session.timerRunning) return;
    const timer = window.setInterval(() => setSession(s => {
      if (!s.timerRunning) return s;
      if (s.remainingSeconds <= 1) return { ...s, timerRunning: false, remainingSeconds: 0, focusMinutes: s.focusMinutes + s.focusLength };
      return { ...s, remainingSeconds: s.remainingSeconds - 1 };
    }), 1000);
    return () => window.clearInterval(timer);
  }, [session.timerRunning]);
  useEffect(() => {
    const videos = session.activeSearch?.results.filter(item => item.source === 'youtube' && item.retrieved_at) ?? [];
    if (!videos.length || !session.activeSearch) return;
    const searchId = session.activeSearch.search_id;
    const expires = Math.min(...videos.map(item => new Date(item.retrieved_at!).getTime() + 29 * 24 * 60 * 60 * 1000));
    let timer = 0;
    let stopped = false;
    const expire = () => {
      if (stopped) return;
      const remaining = expires - Date.now();
      if (remaining > 0) { timer = window.setTimeout(expire, Math.min(remaining, 24 * 60 * 60 * 1000)); return; }
      setSession(s => {
        if (s.activeSearch?.search_id !== searchId) return s;
        const expiredIds = s.activeSearch.results.filter(item => item.source === 'youtube').map(item => item.id);
        const completedExpired = s.completedLessonIds.filter(id => expiredIds.includes(id)).length;
        return { ...s, activeSearch: { ...s.activeSearch, results: s.activeSearch.results.filter(item => item.source !== 'youtube') }, completedLessonIds: s.completedLessonIds.filter(id => !expiredIds.includes(id)), completedLessons: Math.max(0, s.completedLessons - completedExpired) };
      });
    };
    expire();
    return () => { stopped = true; window.clearTimeout(timer); };
  }, [session.activeSearch]);
  const actions: SessionActions = {
    session,
    setActiveSearch: activeSearch => setSession(s => ({ ...s, activeSearch })),
    recordSearch: (topic, activeSearch) => setSession(s => ({ ...s, activeSearch, searchCount: s.searchCount + 1, topics: [topic, ...s.topics.filter(item => item.toLowerCase() !== topic.toLowerCase())].slice(0, 12) })),
    addTask: (title, minutes) => setSession(s => ({ ...s, tasks: [...s.tasks, { id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, title: title.trim(), minutes, done: false }] })),
    toggleTask: id => setSession(s => ({ ...s, tasks: s.tasks.map(task => task.id === id ? { ...task, done: !task.done } : task) })),
    recordFocus: minutes => setSession(s => ({ ...s, focusMinutes: s.focusMinutes + minutes })),
    recordQuiz: (correct, total) => setSession(s => ({ ...s, quizRuns: s.quizRuns + 1, quizQuestions: s.quizQuestions + total, quizCorrect: s.quizCorrect + correct })),
    recordLesson: () => setSession(s => ({ ...s, completedLessons: s.completedLessons + 1 })),
    toggleLesson: id => setSession(s => {
      const marked = s.completedLessonIds.includes(id);
      return { ...s, completedLessonIds: marked ? s.completedLessonIds.filter(item => item !== id) : [...s.completedLessonIds, id], completedLessons: Math.max(0, s.completedLessons + (marked ? -1 : 1)) };
    }),
    setFocusLength: focusLength => setSession(s => ({ ...s, focusLength, timerRunning: false, remainingSeconds: focusLength * 60 })),
    setStudyMaterial: studyMaterial => setSession(s => ({ ...s, studyMaterial })),
    setChatTurns: chatTurns => setSession(s => ({ ...s, chatTurns })),
    toggleTimer: () => setSession(s => ({ ...s, remainingSeconds: s.remainingSeconds === 0 ? s.focusLength * 60 : s.remainingSeconds, timerRunning: s.remainingSeconds === 0 ? true : !s.timerRunning })),
    resetTimer: () => setSession(s => ({ ...s, timerRunning: false, remainingSeconds: s.focusLength * 60 })),
  };
  return <SessionContext.Provider value={actions}>{children}</SessionContext.Provider>;
}

export function useLearningSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error('Learning tools must be rendered inside LearningSessionProvider.');
  return value;
}

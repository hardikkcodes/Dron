import { useCallback, useEffect, useState } from "react";
import { getCoachProfile, practiceModule, type CoachProfile, type Session } from "./api";
import Icon from "./components/Icon";
import Avatar from "./components/Avatar";
import { useUser } from "./user";
import Endgames from "./pages/Endgames";
import Explore from "./pages/Explore";
import Games from "./pages/Games";
import GameReview from "./pages/GameReview";
import Learn from "./pages/Learn";
import LessonPlayer from "./pages/LessonPlayer";
import LessonsLibrary from "./pages/LessonsLibrary";
import OnboardingFlow from "./pages/OnboardingFlow";
import Me, { type Tool } from "./pages/Me";
import Openings from "./pages/Openings";
import Play from "./pages/Play";
import Profile from "./pages/Profile";
import Puzzles from "./pages/Puzzles";
import Review from "./pages/Review";
import SessionRunner from "./pages/SessionRunner";
import Skills from "./pages/Skills";
import Today from "./pages/Today";
import UnitPage from "./pages/UnitPage";
import ModelGames from "./pages/ModelGames";
import Tournament from "./pages/Tournament";
import Prep from "./pages/Prep";
import Assessments from "./pages/Assessments";
import Guide from "./pages/Guide";
import Tips from "./pages/Tips";
import OpeningLibrary from "./pages/OpeningLibrary";
import OpeningStudy from "./pages/OpeningStudy";
import TipBar from "./components/TipBar";

type Tab = "today" | "learn" | "play" | "me";
type View = { tab: Tab; tool?: Tool | "game" | "lessons" | "lesson" | "unit" | "models" | "study"; gameId?: string; fixGame?: string; lessonId?: string; unitId?: string };

const TABS: { key: Tab; label: string }[] = [
  { key: "today", label: "Home" },
  { key: "learn", label: "Course" },
  { key: "play", label: "Play" },
  { key: "me", label: "Profile" },
];
const TOOL_TITLE: Record<string, string> = {
  games: "Games", game: "Game review", skills: "Skills", puzzles: "Puzzles", review: "Review", openings: "Openings",
  endgames: "Endgames", analysis: "Analysis board", profile: "Coach settings", lessons: "Lessons", lesson: "Lesson",
  unit: "Unit", models: "Model games", tournament: "Tournament", prep: "Opponent prep", assess: "Assessments", guide: "Guide", tips: "Chess tips", theory: "Opening library", study: "Opening study",
};

export default function App() {
  const [view, setView] = useState<View>({ tab: "today" });
  const [session, setSession] = useState<Session | null>(null); // a running guided session
  const [profile, setProfile] = useState<CoachProfile | null>(null);
  const [todayKey, setTodayKey] = useState(0);
  const [theme, setTheme] = useState<string | null>(null);
  const [openTab, setOpenTab] = useState<"explore" | "repertoire" | "drill" | "mine">("explore");
  const [openLine, setOpenLine] = useState<string[]>([]);
  const [playFrom, setPlayFrom] = useState<string[] | null>(null);
  const [playColor, setPlayColor] = useState<"white" | "black" | undefined>(undefined);

  useEffect(() => {
    getCoachProfile().then(setProfile).catch(() => {});
  }, []);

  const go = useCallback((v: View) => {
    setView(v);
    window.scrollTo({ top: 0 });
  }, []);
  const tool = (t: Tool | "game", extra: Partial<View> = {}) => go({ tab: view.tab === "learn" ? "learn" : "me", tool: t, ...extra });
  const openGame = (id: string) => go({ tab: "me", tool: "game", gameId: id });

  const [unitKey, setUnitKey] = useState(0);
  const openUnit = (id: string) => go({ tab: "learn", tool: "unit", unitId: id });
  const exitSession = (s?: Session) => {
    setSession(null);
    setTodayKey((k) => k + 1);
    // A unit's own session returns to the unit page (refreshed); today's session returns Home.
    if (s?.ephemeral && view.tool === "unit") {
      setUnitKey((k) => k + 1);
      window.scrollTo({ top: 0 });
      return;
    }
    go({ tab: "today" });
  };

  // ------------------------------------------------------------- content
  let content: JSX.Element;
  if (session) {
    content = <SessionRunner session={session} onExit={exitSession} />;
  } else if (view.tool) {
    const back = (
      <div className="crumbs">
        <button className="link" onClick={() => go({ tab: view.tab })}>
          <Icon name="back" size={14} /> {view.tab === "learn" ? "Course" : "Profile"}
        </button>
        <span className="faint">»</span>
        <b>{TOOL_TITLE[view.tool]}</b>
      </div>
    );
    let page: JSX.Element;
    switch (view.tool) {
      case "games": page = <Games onOpen={openGame} />; break;
      case "game":
        page = view.fixGame ? (
          <Review gameId={view.fixGame} onDone={() => go({ ...view, fixGame: undefined })} onOpenGame={openGame}
            onTrain={(t) => { setTheme(t); tool("puzzles"); }} />
        ) : (
          <GameReview gameId={view.gameId!} onBack={() => tool("games")} onTrain={(t) => { setTheme(t); tool("puzzles"); }}
            onFix={(id) => go({ ...view, fixGame: id })} onExploreLine={(m) => { setOpenLine(m); setOpenTab("explore"); tool("openings"); }}
            onOpenUnit={openUnit} />
        );
        break;
      case "skills": page = <Skills onTrain={(t) => { setTheme(t); tool("puzzles"); }} />; break;
      case "puzzles": page = <Puzzles theme={theme} onThemeChange={setTheme} />; break;
      case "review":
        page = <Review onDone={() => go({ tab: "today" })} onOpenGame={openGame} onTrain={(t) => { setTheme(t); tool("puzzles"); }} />;
        break;
      case "openings":
        page = <Openings tab={openTab} onTab={setOpenTab} line={openLine} onLine={setOpenLine}
          onPlayFrom={(m) => { setPlayFrom(m); go({ tab: "play" }); }} onSwitchLearn={() => tool("endgames")} />;
        break;
      case "endgames": page = <Endgames lesson={null} onLesson={() => {}} onOpenGame={openGame} onSwitchLearn={() => tool("openings")} />; break;
      case "analysis": page = <Explore />; break;
      case "lessons": page = <LessonsLibrary onOpen={(id) => go({ tab: view.tab, tool: "lesson", lessonId: id })} />; break;
      case "lesson":
        page = <LessonPlayer lessonId={view.lessonId!} onDone={() => go({ tab: view.tab, tool: "lessons" })} />;
        break;
      case "models": page = <ModelGames />; break;
      case "tournament": page = <Tournament onPlay={() => go({ tab: "play" })} onOpenGame={openGame} />; break;
      case "prep": page = <Prep onOpenUnit={openUnit} />; break;
      case "assess": page = <Assessments />; break;
      case "guide": page = <Guide />; break;
      case "tips": page = <Tips />; break;
      case "theory": page = <OpeningLibrary onStudy={(id) => go({ tab: view.tab, tool: "study", unitId: id })} />; break;
      case "study":
        page = (
          <OpeningStudy key={view.unitId} unitId={view.unitId!} onOpenUnit={openUnit}
            onLesson={(id) => go({ tab: view.tab, tool: "lesson", lessonId: id })}
            onPlayFrom={(m, c) => { setPlayFrom(m); setPlayColor(c); go({ tab: "play" }); }} />
        );
        break;
      case "unit":
        page = <UnitPage key={`${view.unitId}-${unitKey}`} unitId={view.unitId!} onStart={setSession}
          onStudy={(id) => go({ tab: view.tab, tool: "study", unitId: id })} />;
        break;
      case "profile": page = <Profile onSaved={(p) => { setProfile(p); setTodayKey((k) => k + 1); }} />; break;
      default: page = <div />;
    }
    content = <>{back}{page}</>;
  } else if (view.tab === "today") {
    content = <Today refreshKey={todayKey} onStart={(t) => setSession(t.session)} onOpenLearn={() => go({ tab: "learn" })} onOpenUnit={openUnit}
      onTool={(t) => (t === "play" ? go({ tab: "play" }) : t === "assess" || t === "tournament" ? go({ tab: "me", tool: t })
        : go({ tab: "learn", tool: t === "lessons" ? "lessons" : "puzzles" }))} />;
  } else if (view.tab === "learn") {
    content = (
      <Learn
        onPractice={(m) => practiceModule(m.id).then(setSession).catch(() => {})}
        onOpenUnit={openUnit}
        onLibrary={(w) => go({ tab: "learn", tool: w })}
        onModels={() => go({ tab: "learn", tool: "models" })}
        onTheory={() => go({ tab: "learn", tool: "theory" })}
        onAssess={() => go({ tab: "learn", tool: "assess" })}
        onLessons={() => go({ tab: "learn", tool: "lessons" })}
        onTool={(t) => (t === "play" ? go({ tab: "play" }) : go({ tab: "learn", tool: "puzzles" }))}
      />
    );
  } else if (view.tab === "play") {
    content = (
      <Play key={`${playFrom?.join("")}-${playColor}`} startLine={playFrom} startColor={playColor}
        onClearStart={() => { setPlayFrom(null); setPlayColor(undefined); }}
        onFix={(id) => go({ tab: "me", tool: "game", gameId: id, fixGame: id })} onOpenGame={openGame} />
    );
  } else {
    content = <Me onTool={(t) => go({ tab: "me", tool: t })} />;
  }

  if (profile && !profile.onboarded) {
    return <OnboardingFlow onDone={(p) => { setProfile(p); setTodayKey((k) => k + 1); go({ tab: "today" }); }} />;
  }

  return (
    <div className={`shell ${session ? "in-session" : ""}`}>
      <header className="site-header">
        <div className="header-inner">
          <button className="logo" onClick={() => { setSession(null); go({ tab: "today" }); }} aria-label="Dron home">
            <span className="logo-mark">द</span>
            <span className="logo-word"><i>D</i><i>r</i><i>o</i><i>n</i></span>
            <span className="logo-tag">your chess guru</span>
          </button>
          <UserBox onOpen={() => { setSession(null); go({ tab: "me" }); }} />
        </div>
        {!session && (
          <nav className="menu">
            {TABS.map((t) => (
              <button key={t.key} className={`menu-item ${view.tab === t.key ? "active" : ""}`} onClick={() => go({ tab: t.key })}>
                {t.label}
              </button>
            ))}
            <span className="menu-spacer" />
            <button className="menu-item minor" onClick={() => go({ tab: "learn", tool: "puzzles" })}>Puzzles</button>
            <button className="menu-item minor" onClick={() => go({ tab: "me", tool: "games" })}>Games</button>
            <button className={`menu-item minor ${view.tool === "guide" ? "active" : ""}`} onClick={() => go({ tab: "me", tool: "guide" })}>Guide</button>
          </nav>
        )}
        {!session && <TipBar onAll={() => go({ tab: "me", tool: "tips" })} />}
      </header>

      <main className="page-wrap">{content}</main>

      {!session && (
        <footer className="site-footer">
          <div>
            <b>Dron</b> &copy; {new Date().getFullYear()} · free · private · runs on your computer · <Clock />
          </div>
          <div className="footer-badges">
            <span className="badge88">STOCKFISH POWERED</span>
            <span className="badge88 alt">100% FREE</span>
            <span className="badge88 dark">BEST VIEWED AT 1024×768</span>
          </div>
        </footer>
      )}
    </div>
  );
}

function UserBox({ onOpen }: { onOpen: () => void }) {
  const user = useUser();
  return (
    <div className="user-box">
      <Avatar user={user} size={28} />
      <button className="link" onClick={onOpen}>{user?.name || "Set your name"}</button>
      <span className="faint">|</span>
      <button className="link" onClick={onOpen}>Profile</button>
    </div>
  );
}

function Clock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(id);
  }, []);
  const d = now.toLocaleDateString("en-US", { month: "short", day: "2-digit", year: "numeric" }).replace(/,/g, "");
  const t = now.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  return <span>Local time: <b>{d.replace(/ /g, "/")} {t}</b></span>;
}

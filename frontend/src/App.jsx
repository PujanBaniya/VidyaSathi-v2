
import Sidebar from "./components/Sidebar";
import "./App.css";
import Header from "./components/Header";
import FeatureCard from "./components/FeatureCard";

import StudentDashboard from "./pages/StudentDashboard";
import StudyAssistant from "./pages/StudyAssistant";
import QuizPractice from "./pages/QuizPractice";

import { Routes, Route } from "react-router-dom";

function App() {
  const features = [
    {
      id: "AI Study Assistant",
      icon: "🤖",
      title: "AI Study Assistant",
      description: "Organize your study sessions and revision.",
      color: "purple",
      linkText: "Plan your study",
      link: "/study-assistant",
    },
    {
      id: "papers",
      icon: "📚",
      title: "Past Questions",
      description: "Practice IOE questions and prepare for your exams.",
      color: "purple",
      linkText: "Explore questions",
      link: "https://digitalnce.com/ioe_questions/?p=question",
    },
    {
      id: "Quiz Practice",
      icon: "🎯",
      title: "Quiz Practice",
      description: "Test your knowledge with interactive viva questions.",
      color: "orange",
      linkText: "Practice viva",
      link: "/quiz-practice",

    },
    {
      id: "progress",
      icon: "📈",
      title: "Student Progress",
      description: "Track your learning and identify topics to improve.",
      color: "green",
      linkText: "View progress",
      link: "/dashboard",
    },
    // {
    //   id: "study-plan",
    //   icon: "📅",
    //   title: "Study Planner",
    //   description: "Organize your study sessions and revision.",
    //   color: "purple",
    //   linkText: "Plan your study",
    //   link: "/study-planner",
    // },
  ];

  return (
    <div className="app">
      <Sidebar />

      <main className="main-content">
        <Routes>
          {/* Home Dashboard */}
          <Route
            path="/"
            element={
              <>
                <Header
                  title="Welcome to VidyaSathi 👋"
                  subtitle="Learn smarter. Practice better. Prepare with confidence."
                />

                <section className="search-section" id="ai-study">
                  <h2>What do you want to learn today?</h2>

                  <p>
                    Ask a question, understand a concept, or prepare for exams.
                  </p>

                  <form
                    className="search-box"
                    onSubmit={(event) => {
                      event.preventDefault();
                      window.location.href = "/study-assistant";
                    }}
                  >
                    <input
                      type="text"
                      placeholder="Ask anything about your engineering subjects..."
                      aria-label="Ask a study question"
                    />

                    <button type="submit">
                      Ask AI ↗
                    </button>
                  </form>
                </section>

                <section className="section">
                  <div className="section-heading">
                    <h2>Quick access</h2>
                    <p>Choose how you want to study.</p>
                  </div>

                  <div className="feature-grid">
                    {features.map((feature) => (
                      <FeatureCard
                        key={feature.id}
                        icon={feature.icon}
                        title={feature.title}
                        description={feature.description}
                        color={feature.color}
                        linkText={feature.linkText}
                        to={feature.link}
                      />
                    ))}
                  </div>
                </section>

                <section className="bottom-panel">
                  <div>
                    <p className="eyebrow">YOUR NEXT STEP</p>

                    <h2>Build strong fundamentals.</h2>

                    <p>
                      Start with a difficult topic, ask questions, and keep
                      practicing.
                    </p>
                  </div>

                  <div className="study-symbol">✦</div>
                </section>

                <footer>
                  VidyaSathi · Your AI-powered engineering study companion
                </footer>
              </>
            }
          />

          {/* Student Learning Dashboard */}
          <Route
            path="/dashboard"
            element={<StudentDashboard />}
          />

          {/* AI Study Assistant */}
          <Route
            path="/study-assistant"
            element={<StudyAssistant />}
          />

          {/* AI Viva / Quiz Practice */}
          <Route
            path="/quiz-practice"
            element={<QuizPractice />}
          />
        </Routes>
      </main>
    </div>
  );
}

export default App;

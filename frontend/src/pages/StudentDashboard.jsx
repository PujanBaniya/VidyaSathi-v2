import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import "./StudentDashboard.css";

const STUDENT_ID = "student_001";

function StudentDashboard() {
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchProfile = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(
        `/api/quiz/students/${STUDENT_ID}/profile`
      );

      if (!response.ok) {
        throw new Error("Unable to load student profile.");
      }

      const data = await response.json();
      setProfile(data);
    } catch (err) {
      console.error("Dashboard error:", err);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProfile();
  }, [fetchProfile]);

  const getPercentage = (value) => {
    const number = Number(value);

    if (!Number.isFinite(number)) return 0;

    // Support either decimal scores (0.47) or percentage scores (47).
    return Math.round(number <= 1 ? number * 100 : number);
  };

  if (loading) {
    return (
      <div className="dashboard-container">
        <div className="dashboard-loading">
          Loading your learning dashboard...
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-container">
        <div className="dashboard-error">
          <h2>Unable to load dashboard</h2>
          <p>{error}</p>
          <button onClick={fetchProfile}>Try Again</button>
        </div>
      </div>
    );
  }

  const proficiency = getPercentage(profile?.proficiency_score);
  const lastScore =
    profile?.last_quiz_score == null
      ? null
      : getPercentage(profile.last_quiz_score);

  const totalQuizzes = profile?.total_quizzes ?? 0;
  const totalQuestions = profile?.total_questions ?? 0;
  const correctAnswers = profile?.correct_answers ?? 0;
  const incorrectAnswers = Math.max(
    0,
    totalQuestions - correctAnswers
  );

  const difficulty = profile?.current_difficulty || "medium";

  return (
    <div className="dashboard-container">
      {/* Header */}
      <div className="dashboard-header">
        <div>
          <p className="dashboard-subtitle">STUDENT OVERVIEW</p>
          <h1>Welcome to VidyaSathi 👋</h1>
          <p className="dashboard-description">
            Track your learning progress and continue improving your
            knowledge.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={fetchProfile}
        >
          ↻ Refresh
        </button>
      </div>

      {/* Main statistics */}
      <div className="dashboard-stats">
        <div className="stat-card">
          <div className="stat-icon purple">📚</div>
          <p>Total Quizzes</p>
          <h2>{totalQuizzes}</h2>
          <span>Quizzes completed</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue">🎯</div>
          <p>Proficiency</p>
          <h2>{proficiency}%</h2>
          <span>Your learning progress</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">✓</div>
          <p>Correct Answers</p>
          <h2>{correctAnswers}</h2>
          <span>Out of {totalQuestions} questions</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange">📝</div>
          <p>Incorrect Answers</p>
          <h2>{incorrectAnswers}</h2>
          <span>Questions to improve</span>
        </div>
      </div>

      {/* Learning progress */}
      <div className="dashboard-content-grid">
        <section className="dashboard-panel">
          <h2>Learning Progress</h2>
          <p className="panel-description">
            Your current overall proficiency level.
          </p>

          <div className="progress-details">
            <div className="progress-label">
              <span>Overall Proficiency</span>
              <strong>{proficiency}%</strong>
            </div>

            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${Math.min(100, Math.max(0, proficiency))}%`,
                }}
              />
            </div>
          </div>

          <div className="progress-footer">
            <span>Keep practicing to improve your score.</span>
          </div>
        </section>

        {/* Adaptive learning */}
        <section className="dashboard-panel adaptive-panel">
          <h2>Adaptive Learning Profile</h2>
          <p className="panel-description">
            Your recommended learning level based on quiz performance.
          </p>

          <div className="difficulty-display">
            <span className="difficulty-label">
              Recommended Difficulty
            </span>

            <span
              className={`difficulty-badge ${difficulty.toLowerCase()}`}
            >
              {difficulty.toUpperCase()}
            </span>
          </div>

          <div className="adaptive-info">
            <p>
              <strong>Last Topic:</strong>{" "}
              {profile?.last_topic || "No topic attempted yet"}
            </p>

            <p>
              <strong>Last Quiz Score:</strong>{" "}
              {lastScore === null ? "Not available" : `${lastScore}%`}
            </p>
          </div>
        </section>
      </div>

      {/* Learning actions */}
      <section className="dashboard-actions">
        <h2>Continue Your Learning</h2>
        <p>
          Choose an activity to continue your personalized learning
          journey.
        </p>

        <div className="action-cards">
          <div className="action-card">
            <div className="action-icon">🤖</div>
            <h3>AI Study Assistant</h3>
            <p>
              Ask academic questions and get answers grounded in your
              study materials.
            </p>
            <button
              onClick={() => navigate("/study-assistant")}
            >
              Start Learning →
            </button>
          </div>

          <div className="action-card">
            <div className="action-icon">🧠</div>
            <h3>AI Quiz Practice</h3>
            <p>
              Generate quizzes and test your understanding with
              adaptive difficulty.
            </p>
            <button
              onClick={() => navigate("/quiz-practice")}
            >
              Practice Now →
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

export default StudentDashboard;
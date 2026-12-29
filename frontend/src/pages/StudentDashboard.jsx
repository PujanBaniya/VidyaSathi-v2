
import React, {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  useNavigate,
  useLocation,
} from "react-router-dom";

import "./StudentDashboard.css";

const STUDENT_ID = "student_001";

function StudentDashboard() {
  const navigate = useNavigate();
  const location = useLocation();

  const [profile, setProfile] = useState(null);
  const [history, setHistory] = useState([]);
  const [topicPerformance, setTopicPerformance] = useState([]);
  const [progress, setProgress] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // --------------------------------------------------
  // FETCH ALL DASHBOARD DATA
  // --------------------------------------------------

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const endpoints = [
        `/api/quiz/students/${STUDENT_ID}/profile`,
        `/api/quiz/students/${STUDENT_ID}/history?limit=20`,
        `/api/quiz/students/${STUDENT_ID}/topic-performance`,
        `/api/quiz/students/${STUDENT_ID}/progress?limit=100`,
      ];

      const responses = await Promise.all(
        endpoints.map((endpoint) => fetch(endpoint))
      );

      for (const response of responses) {
        if (!response.ok) {
          throw new Error(
            `Dashboard API request failed (${response.status}).`
          );
        }
      }

      const [
        profileData,
        historyData,
        topicData,
        progressData,
      ] = await Promise.all(
        responses.map((response) => response.json())
      );

      setProfile(profileData);
      setHistory(historyData.history || []);
      setTopicPerformance(topicData.topics || []);
      setProgress(progressData.progress || []);

    } catch (err) {
      console.error("Dashboard error:", err);
      setError(err.message || "Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  // --------------------------------------------------
  // NAVIGATION: SCROLL TO PROGRESS SECTION
  // --------------------------------------------------

  useEffect(() => {
    if (location.hash !== "#progress") {
      return;
    }

    const timer = setTimeout(() => {
      document.getElementById("progress")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 150);

    return () => clearTimeout(timer);
  }, [location, loading]);

  // --------------------------------------------------
  // HELPERS
  // --------------------------------------------------

  const getPercentage = (value) => {
    const number = Number(value);

    if (!Number.isFinite(number)) return 0;

    return Math.min(
      100,
      Math.max(
        0,
        Math.round(number <= 1 ? number * 100 : number)
      )
    );
  };

  const formatDate = (dateValue) => {
    if (!dateValue) return "Not available";

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
      return "Not available";
    }

    return date.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const getDifficultyClass = (difficulty) => {
    const value = (difficulty || "medium").toLowerCase();

    if (["easy", "medium", "hard"].includes(value)) {
      return value;
    }

    return "medium";
  };

  // --------------------------------------------------
  // DERIVED STATISTICS
  // --------------------------------------------------

  const proficiency = getPercentage(profile?.proficiency_score);

  const lastScore =
    profile?.last_quiz_score == null
      ? null
      : getPercentage(profile.last_quiz_score);

  const totalQuizzes = Number(profile?.total_quizzes || 0);
  const totalQuestions = Number(profile?.total_questions || 0);
  const correctAnswers = Number(profile?.correct_answers || 0);

  const incorrectAnswers = topicPerformance.reduce(
    (total, topic) =>
      total + Number(topic.incorrect_answers || 0),
    0
  );

  const unansweredAnswers = topicPerformance.reduce(
    (total, topic) =>
      total + Number(topic.unanswered_questions || 0),
    0
  );

  const difficulty = getDifficultyClass(
    profile?.current_difficulty
  );

  const weakestTopic = topicPerformance.length
    ? [...topicPerformance].sort(
        (a, b) =>
          Number(a.accuracy || 0) -
          Number(b.accuracy || 0)
      )[0]
    : null;

  const strongestTopic = topicPerformance.length
    ? [...topicPerformance].sort(
        (a, b) =>
          Number(b.accuracy || 0) -
          Number(a.accuracy || 0)
      )[0]
    : null;

  const averageTopicAccuracy = useMemo(() => {
    if (!topicPerformance.length) return 0;

    const totalQuestions = topicPerformance.reduce(
      (sum, topic) =>
        sum + Number(topic.total_questions || 0),
      0
    );

    const totalCorrect = topicPerformance.reduce(
      (sum, topic) =>
        sum + Number(topic.correct_answers || 0),
      0
    );

    return totalQuestions
      ? Math.round((totalCorrect / totalQuestions) * 100)
      : 0;
  }, [topicPerformance]);

  // --------------------------------------------------
  // PROGRESS CHART DATA
  // --------------------------------------------------

  const chartPoints = useMemo(() => {
    if (!progress.length) return [];

    const width = 700;
    const height = 230;
    const horizontalPadding = 35;
    const verticalPadding = 25;

    return progress.map((attempt, index) => {
      const score = Math.min(
        100,
        Math.max(
          0,
          Number(attempt.score_percentage || 0)
        )
      );

      const x =
        progress.length === 1
          ? width / 2
          : horizontalPadding +
            (index / (progress.length - 1)) *
              (width - horizontalPadding * 2);

      const y =
        height -
        verticalPadding -
        (score / 100) *
          (height - verticalPadding * 2);

      return {
        ...attempt,
        x,
        y,
        score,
      };
    });
  }, [progress]);

  const chartPolyline = chartPoints
    .map((point) => `${point.x},${point.y}`)
    .join(" ");

  const chartArea = chartPoints.length
    ? `35,205 ${chartPolyline} 665,205`
    : "";

  // --------------------------------------------------
  // LOADING STATE
  // --------------------------------------------------

  if (loading) {
    return (
      <div className="dashboard-container">
        <div className="dashboard-loading">
          <div className="loading-spinner" />
          <p>Loading your learning dashboard...</p>
        </div>
      </div>
    );
  }

  // --------------------------------------------------
  // ERROR STATE
  // --------------------------------------------------

  if (error) {
    return (
      <div className="dashboard-container">
        <div className="dashboard-error">
          <h2>Unable to load dashboard</h2>
          <p>{error}</p>

          <button onClick={fetchDashboardData}>
            Try Again
          </button>
        </div>
      </div>
    );
  }

  // --------------------------------------------------
  // MAIN DASHBOARD
  // --------------------------------------------------

  return (
    <div className="dashboard-container">

      {/* HEADER */}
      <div className="dashboard-header">
        <div>
          <p className="dashboard-subtitle">
            STUDENT OVERVIEW
          </p>

          <h1>Welcome to VidyaSathi 👋</h1>

          <p className="dashboard-description">
            Track your learning progress and continue improving
            your knowledge.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={fetchDashboardData}
        >
          ↻ Refresh
        </button>
      </div>

      {/* MAIN STATISTICS */}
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
          <span>Unanswered: {unansweredAnswers}</span>
        </div>

      </div>

      {/* LEARNING PROGRESS AND ADAPTIVE PROFILE */}
      <div className="dashboard-content-grid">

        <section
          id="progress"
          className="dashboard-panel"
        >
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
                style={{ width: `${proficiency}%` }}
              />
            </div>
          </div>

          <div className="progress-footer">
            Keep practicing to improve your score.
          </div>
        </section>

        <section className="dashboard-panel adaptive-panel">
          <h2>Adaptive Learning Profile</h2>

          <p className="panel-description">
            Your recommended learning level based on quiz
            performance.
          </p>

          <div className="difficulty-display">
            <span className="difficulty-label">
              Recommended Difficulty
            </span>

            <span className={`difficulty-badge ${difficulty}`}>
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
              {lastScore === null
                ? "Not available"
                : `${lastScore}%`}
            </p>
          </div>
        </section>

      </div>

      {/* TOPIC PERFORMANCE SUMMARY */}
      <section className="dashboard-panel analytics-section">

        <div className="section-heading">
          <div>
            <h2>Topic-wise Performance</h2>

            <p className="panel-description">
              Understand which topics you have mastered and
              which need more practice.
            </p>
          </div>

          <div className="analytics-summary">
            <span>Overall topic accuracy</span>
            <strong>{averageTopicAccuracy}%</strong>
          </div>
        </div>

        {topicPerformance.length === 0 ? (
          <div className="empty-state">
            <span>📊</span>
            <h3>No topic performance yet</h3>
            <p>
              Complete a quiz to see your topic-wise performance.
            </p>
          </div>
        ) : (
          <>
            <div className="topic-insights">

              <div className="topic-insight-card weak-insight">
                <span>Needs more practice</span>
                <h3>{weakestTopic.topic}</h3>
                <strong>
                  {getPercentage(weakestTopic.accuracy)}% accuracy
                </strong>
              </div>

              <div className="topic-insight-card strong-insight">
                <span>Strongest topic</span>
                <h3>{strongestTopic.topic}</h3>
                <strong>
                  {getPercentage(strongestTopic.accuracy)}% accuracy
                </strong>
              </div>

            </div>

            <div className="topic-performance-list">
              {topicPerformance.map((topic) => {
                const accuracy = getPercentage(topic.accuracy);

                return (
                  <div
                    className="topic-performance-item"
                    key={topic.topic}
                  >
                    <div className="topic-performance-header">
                      <div>
                        <h3>{topic.topic}</h3>

                        <span>
                          {topic.total_quizzes} quiz attempts ·{" "}
                          {topic.total_questions} questions
                        </span>
                      </div>

                      <strong>{accuracy}%</strong>
                    </div>

                    <div className="topic-progress-track">
                      <div
                        className="topic-progress-fill"
                        style={{ width: `${accuracy}%` }}
                      />
                    </div>

                    <div className="topic-performance-footer">
                      <span>
                        Correct: {topic.correct_answers}
                      </span>

                      <span>
                        Incorrect: {topic.incorrect_answers}
                      </span>

                      <span>
                        Unanswered: {topic.unanswered_questions}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}

      </section>

      {/* SCORE PROGRESS CHART */}
      <section className="dashboard-panel analytics-section">

        <div className="section-heading">
          <div>
            <h2>Quiz Score Progress</h2>

            <p className="panel-description">
              Track how your quiz scores change over time.
            </p>
          </div>

          <div className="analytics-summary">
            <span>Recorded attempts</span>
            <strong>{progress.length}</strong>
          </div>
        </div>

        {chartPoints.length === 0 ? (
          <div className="empty-state">
            <span>📈</span>
            <h3>No progress data available</h3>
            <p>
              Your score history will appear here after completing
              quizzes.
            </p>
          </div>
        ) : (
          <div className="progress-chart-container">

            <div className="chart-legend">
              <span className="chart-legend-dot" />
              Quiz score (%)
            </div>

            <svg
              className="progress-chart"
              viewBox="0 0 700 230"
              role="img"
              aria-label="Quiz scores across completed attempts"
            >
              {[0, 25, 50, 75, 100].map((value) => {
                const y = 205 - (value / 100) * 180;

                return (
                  <g key={value}>
                    <line
                      x1="35"
                      y1={y}
                      x2="665"
                      y2={y}
                      className="chart-grid-line"
                    />

                    <text
                      x="25"
                      y={y + 4}
                      textAnchor="end"
                      className="chart-axis-label"
                    >
                      {value}
                    </text>
                  </g>
                );
              })}

              {chartPoints.length > 1 && (
                <polygon
                  points={chartArea}
                  className="chart-area"
                />
              )}

              {chartPoints.length > 1 && (
                <polyline
                  points={chartPolyline}
                  className="chart-line"
                />
              )}

              {chartPoints.map((point) => (
                <g key={point.quiz_id}>
                  <circle
                    cx={point.x}
                    cy={point.y}
                    r="5"
                    className="chart-point"
                  >
                    <title>
                      {point.topic}: {point.score}%
                    </title>
                  </circle>
                </g>
              ))}
            </svg>

            <div className="chart-attempt-labels">
              {chartPoints.map((point) => (
                <div key={point.quiz_id}>
                  <span>Attempt {point.attempt_number}</span>
                  <strong>{Math.round(point.score)}%</strong>
                </div>
              ))}
            </div>

          </div>
        )}

      </section>

      {/* QUIZ HISTORY */}
      <section className="dashboard-panel analytics-section">

        <div className="section-heading">
          <div>
            <h2>Quiz History</h2>

            <p className="panel-description">
              Review your previous quiz attempts and results.
            </p>
          </div>

          <span className="history-count">
            {history.length} recent attempts
          </span>
        </div>

        {history.length === 0 ? (
          <div className="empty-state">
            <span>📚</span>
            <h3>No quiz history available</h3>
            <p>
              Complete your first quiz to see your history here.
            </p>

            <button
              className="primary-button"
              onClick={() => navigate("/quiz-practice")}
            >
              Start a Quiz
            </button>
          </div>
        ) : (
          <div className="history-table-wrapper">
            <table className="history-table">
              <thead>
                <tr>
                  <th>Topic</th>
                  <th>Difficulty</th>
                  <th>Date</th>
                  <th>Correct</th>
                  <th>Incorrect</th>
                  <th>Unanswered</th>
                  <th>Score</th>
                </tr>
              </thead>

              <tbody>
                {history.map((attempt) => (
                  <tr key={attempt.quiz_id}>
                    <td className="history-topic">
                      {attempt.topic}
                    </td>

                    <td>
                      <span
                        className={`difficulty-badge ${getDifficultyClass(
                          attempt.difficulty
                        )}`}
                      >
                        {attempt.difficulty}
                      </span>
                    </td>

                    <td>{formatDate(attempt.submitted_at)}</td>

                    <td className="correct-cell">
                      {attempt.correct_answers}
                    </td>

                    <td className="incorrect-cell">
                      {attempt.incorrect_answers}
                    </td>

                    <td>
                      {attempt.unanswered_questions}
                    </td>

                    <td>
                      <span className="score-badge">
                        {getPercentage(attempt.score_percentage)}%
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

      </section>

      {/* LEARNING ACTIONS */}
      <section className="dashboard-actions">

        <h2>Continue Your Learning</h2>

        <p>
          Choose an activity to continue your personalized
          learning journey.
        </p>

        <div className="action-cards">

          <div className="action-card">
            <div className="action-icon">🤖</div>

            <h3>AI Study Assistant</h3>

            <p>
              Ask academic questions and get answers grounded
              in your study materials.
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
              Generate quizzes and test your understanding
              with adaptive difficulty.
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

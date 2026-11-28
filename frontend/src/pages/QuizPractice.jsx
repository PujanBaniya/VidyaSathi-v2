
import { useState } from "react";

function QuizPractice() {
  const [studentId, setStudentId] = useState("student_001");
  const [topic, setTopic] = useState("RPC and RMI");
  const [difficulty, setDifficulty] = useState("medium");
  const [numQuestions, setNumQuestions] = useState(5);

  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [profile, setProfile] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Get a consistent question ID
  function getQuestionId(question, index) {
    return question.question_id || question.id || `Q${index + 1}`;
  }

  // Normalize options returned by the backend
  function getOptions(options) {
    if (Array.isArray(options)) {
      return options.map((option) => ({
        key: option.option_id ?? option.value ?? option.id,
        label:
          option.label ??
          option.text ??
          option.value ??
          "",
      }));
    }

    if (options && typeof options === "object") {
      return Object.entries(options).map(([key, value]) => ({
        key,
        label:
          typeof value === "string"
            ? value
            : value.label ?? value.text ?? key,
      }));
    }

    return [];
  }

  // Generate a quiz
  async function generateQuiz(event) {
    event.preventDefault();

    if (!studentId.trim() || !topic.trim()) {
      setError("Please enter your student ID and topic.");
      return;
    }

    setLoading(true);
    setError("");

    setQuiz(null);
    setResult(null);
    setProfile(null);
    setAnswers({});

    try {
      const response = await fetch("/api/quiz/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          student_id: studentId.trim(),
          topic: topic.trim(),
          num_questions: Number(numQuestions),
          difficulty,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
            data.message ||
            "Quiz generation failed."
        );
      }

      if (!data.quiz_id || !Array.isArray(data.questions)) {
        throw new Error(
          "The backend returned an unexpected quiz response."
        );
      }

      setQuiz(data);
    } catch (err) {
      console.error("Quiz generation error:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Select an answer
  function selectAnswer(questionId, option) {
    setAnswers((previous) => ({
      ...previous,
      [questionId]: option,
    }));

    setError("");
  }

  // Count only answered questions belonging to the current quiz
  function getAnsweredCount() {
    if (!quiz) return 0;

    return quiz.questions.filter((question, index) => {
      const questionId = getQuestionId(question, index);
      return Boolean(answers[questionId]);
    }).length;
  }

  // Submit quiz
  // Unanswered questions are allowed
  async function submitQuiz() {
    console.log("Submit button clicked.");

    if (!quiz || loading) return;

    setLoading(true);
    setError("");

    try {
      // Send selected answers to the backend.
      // Missing answers will be counted as unanswered.
      const response = await fetch("/api/quiz/submit", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          quiz_id: quiz.quiz_id,
          answers: answers,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
            data.message ||
            "Quiz submission failed."
        );
      }

      console.log("Quiz submission successful:", data);

      setResult(data);
      setQuiz(null);

      // Retrieve updated student profile
      try {
        const profileResponse = await fetch(
          `/api/quiz/students/${encodeURIComponent(
            studentId.trim()
          )}/profile`
        );

        if (profileResponse.ok) {
          const profileData = await profileResponse.json();
          setProfile(profileData);
        }
      } catch (profileError) {
        console.error(
          "Could not retrieve student profile:",
          profileError
        );
      }
    } catch (err) {
      console.error("Quiz submission error:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Start another quiz
  function startNewQuiz() {
    setQuiz(null);
    setResult(null);
    setProfile(null);
    setAnswers({});
    setError("");
  }

  return (
    <div style={styles.page}>
      {/* Page heading */}
      <div style={styles.header}>
        <p style={styles.eyebrow}>
          VIDYASATHI LEARNING
        </p>

        <h1>🎤 AI Viva & Quiz Practice</h1>

        <p style={styles.subtitle}>
          Test your knowledge, evaluate your performance,
          and improve your learning with adaptive quizzes.
        </p>
      </div>

      {/* Error message */}
      {error && (
        <div style={styles.error}>
          {error}
        </div>
      )}

      {/* Quiz configuration */}
      {!quiz && !result && (
        <form
          onSubmit={generateQuiz}
          style={styles.card}
        >
          <h2>Configure your practice</h2>

          <label style={styles.label}>
            Student ID
          </label>

          <input
            style={styles.input}
            value={studentId}
            onChange={(event) =>
              setStudentId(event.target.value)
            }
            placeholder="Enter your student ID"
            required
          />

          <label style={styles.label}>
            Select topic
          </label>

          <input
            style={styles.input}
            value={topic}
            onChange={(event) =>
              setTopic(event.target.value)
            }
            placeholder="Example: RPC, RMI, Computer Networks"
            required
          />

          <label style={styles.label}>
            Difficulty
          </label>

          <select
            style={styles.input}
            value={difficulty}
            onChange={(event) =>
              setDifficulty(event.target.value)
            }
          >
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>

          <label style={styles.label}>
            Number of questions
          </label>

          <select
            style={styles.input}
            value={numQuestions}
            onChange={(event) =>
              setNumQuestions(Number(event.target.value))
            }
          >
            <option value={5}>5 Questions</option>
            <option value={10}>10 Questions</option>
            <option value={15}>15 Questions</option>
          </select>

          <button
            type="submit"
            disabled={loading}
            style={{
              ...styles.primaryButton,
              opacity: loading ? 0.6 : 1,
            }}
          >
            {loading
              ? "Generating quiz..."
              : "Generate Quiz →"}
          </button>
        </form>
      )}

      {/* Quiz questions */}
      {quiz && (
        <div style={styles.card}>
          <div style={styles.quizHeading}>
            <div>
              <h2>{quiz.topic}</h2>

              <p style={styles.muted}>
                Difficulty: {quiz.difficulty}
              </p>
            </div>

            <div style={styles.questionCount}>
              {quiz.questions.length} Questions
            </div>
          </div>

          {/* Display questions */}
          {quiz.questions.map((question, index) => {
            const questionId = getQuestionId(
              question,
              index
            );

            const options = getOptions(
              question.options
            );

            return (
              <div
                key={questionId}
                style={styles.question}
              >
                <h3>
                  {index + 1}. {question.question}
                </h3>

                <div style={styles.options}>
                  {options.map((option) => {
                    const selected =
                      answers[questionId] === option.key;

                    return (
                      <button
                        type="button"
                        key={option.key}
                        disabled={loading}
                        onClick={() =>
                          selectAnswer(
                            questionId,
                            option.key
                          )
                        }
                        style={{
                          ...styles.option,
                          backgroundColor: selected
                            ? "#c4b5fd"
                            : "#ffffff",
                          border: selected
                            ? "2px solid #5b35e8"
                            : "1px solid #dbe1ea",
                          color: "#1e293b",
                          fontWeight: selected
                            ? "700"
                            : "400",
                          opacity: loading ? 0.6 : 1,
                        }}
                      >
                        <strong>{option.key}.</strong>{" "}
                        {option.label}

                        {selected && " ✓"}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}

          {/* Answer progress */}
          <div style={styles.progressSection}>
            <p style={styles.muted}>
              Answered: {getAnsweredCount()} /{" "}
              {quiz.questions.length}
            </p>

            <p style={styles.muted}>
              Unanswered:{" "}
              {quiz.questions.length - getAnsweredCount()}
            </p>
          </div>

          {/* Submit button */}
          <button
            type="button"
            onClick={submitQuiz}
            disabled={loading}
            style={{
              ...styles.primaryButton,
              opacity: loading ? 0.6 : 1,
              cursor: loading ? "not-allowed" : "pointer",
            }}
          >
            {loading
              ? "Submitting..."
              : "Submit Quiz"}
          </button>

          <p style={styles.submitNote}>
            You can submit your quiz even if some questions
            are unanswered.
          </p>
        </div>
      )}

      {/* Quiz result */}
      {result && (
        <div style={styles.card}>
          <div style={styles.resultHeader}>
            <h2>Quiz Completed!</h2>

            <div style={styles.score}>
              {result.score_percentage ?? 0}%
            </div>

            <p style={styles.muted}>
              Your quiz performance
            </p>
          </div>

          {/* Result statistics */}
          <div style={styles.stats}>
            <div style={styles.statBox}>
              <h3>
                {result.correct_answers ?? 0}
              </h3>
              <p>Correct</p>
            </div>

            <div style={styles.statBox}>
              <h3>
                {result.incorrect_answers ?? 0}
              </h3>
              <p>Incorrect</p>
            </div>

            <div style={styles.statBox}>
              <h3>
                {result.unanswered_questions ?? 0}
              </h3>
              <p>Unanswered</p>
            </div>
          </div>

          {/* Answer explanations */}
          <h3>Answer explanations</h3>

          {(result.feedback || []).map(
            (item, index) => (
              <div
                key={item.question_id || index}
                style={styles.feedback}
              >
                <strong>
                  {item.question_id ||
                    `Question ${index + 1}`}
                </strong>

                <p>
                  Your answer:{" "}
                  {item.selected_option || "Not answered"}
                </p>

                <p>
                  Correct answer: {item.correct_option}
                </p>

                <p
                  style={{
                    color: item.is_correct
                      ? "#15803d"
                      : "#dc2626",
                    fontWeight: "600",
                  }}
                >
                  {item.is_correct
                    ? "✓ Correct"
                    : "✗ Incorrect"}
                </p>

                <p>{item.explanation}</p>
              </div>
            )
          )}

          {/* Adaptive learning profile */}
          {profile && (
            <div style={styles.profile}>
              <h3>
                Your adaptive learning profile
              </h3>

              <p>
                Proficiency:{" "}
                <strong>
                  {profile.proficiency_score}%
                </strong>
              </p>

              <p>
                Recommended difficulty:{" "}
                <strong>
                  {profile.current_difficulty}
                </strong>
              </p>

              <p>
                Total quizzes: {profile.total_quizzes}
              </p>
            </div>
          )}

          {/* Practice again */}
          <button
            type="button"
            onClick={startNewQuiz}
            style={styles.primaryButton}
          >
            Practice Again
          </button>
        </div>
      )}
    </div>
  );
}

// Component styles
const styles = {
  page: {
    padding: "30px",
    maxWidth: "950px",
    margin: "0 auto",
    color: "#1e293b",
  },

  header: {
    marginBottom: "28px",
  },

  eyebrow: {
    color: "#6955f5",
    fontWeight: "700",
    fontSize: "12px",
    letterSpacing: "2px",
  },

  subtitle: {
    color: "#64748b",
    lineHeight: "1.6",
  },

  card: {
    background: "#ffffff",
    padding: "28px",
    borderRadius: "16px",
    boxShadow: "0 4px 20px rgba(0,0,0,0.06)",
    marginBottom: "24px",
  },

  label: {
    display: "block",
    marginTop: "18px",
    marginBottom: "8px",
    fontWeight: "600",
  },

  input: {
    width: "100%",
    padding: "12px",
    border: "1px solid #dbe1ea",
    borderRadius: "8px",
    fontSize: "15px",
    boxSizing: "border-box",
  },

  primaryButton: {
    width: "100%",
    marginTop: "24px",
    padding: "14px",
    border: "none",
    borderRadius: "9px",
    background: "#6955f5",
    color: "#ffffff",
    fontWeight: "600",
    fontSize: "15px",
    cursor: "pointer",
  },

  error: {
    padding: "14px",
    marginBottom: "18px",
    background: "#fee2e2",
    color: "#991b1b",
    borderRadius: "8px",
  },

  muted: {
    color: "#64748b",
  },

  quizHeading: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "12px",
    flexWrap: "wrap",
  },

  questionCount: {
    background: "#ede9fe",
    color: "#5b45d6",
    padding: "8px 12px",
    borderRadius: "8px",
  },

  question: {
    borderTop: "1px solid #e2e8f0",
    paddingTop: "20px",
    marginTop: "20px",
  },

  options: {
    display: "grid",
    gap: "10px",
    marginTop: "14px",
  },

  option: {
    textAlign: "left",
    padding: "14px",
    background: "#f8fafc",
    border: "1px solid #e2e8f0",
    borderRadius: "9px",
    cursor: "pointer",
    fontSize: "14px",
    color: "#1e293b",
  },

  progressSection: {
    marginTop: "24px",
    padding: "12px",
    background: "#f8fafc",
    borderRadius: "9px",
  },

  submitNote: {
    textAlign: "center",
    color: "#64748b",
    fontSize: "13px",
    marginTop: "12px",
  },

  resultHeader: {
    textAlign: "center",
    padding: "15px",
  },

  score: {
    fontSize: "48px",
    fontWeight: "800",
    color: "#6955f5",
  },

  stats: {
    display: "grid",
    gridTemplateColumns: "repeat(3, 1fr)",
    gap: "12px",
    margin: "24px 0",
  },

  statBox: {
    textAlign: "center",
    background: "#f8fafc",
    borderRadius: "10px",
    padding: "15px",
  },

  feedback: {
    background: "#f8fafc",
    borderRadius: "10px",
    padding: "16px",
    marginTop: "12px",
    lineHeight: "1.5",
  },

  profile: {
    background: "#ede9fe",
    borderRadius: "10px",
    padding: "18px",
    marginTop: "22px",
  },
};

export default QuizPractice;

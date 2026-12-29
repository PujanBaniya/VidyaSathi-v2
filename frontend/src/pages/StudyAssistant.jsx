
import { useEffect, useRef, useState } from "react";
import "./StudyAssistant.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const STUDENT_STORAGE_KEY = "vidyasathi_student_id";
const CONVERSATION_STORAGE_KEY = "vidyasathi_conversation_id";

const API_BASE_URL = "";

// Shared promise prevents duplicate student creation
// during React StrictMode development remounts.
let studentInitializationPromise = null;

function getErrorMessage(data) {
  if (typeof data?.detail === "string") return data.detail;
  if (data?.detail) return JSON.stringify(data.detail);
  if (data?.message) return data.message;

  return "Request failed. Please check the backend.";
}

async function apiRequest(url, options = {}) {
  const response = await fetch(`${API_BASE_URL}${url}`, options);

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(getErrorMessage(data));
  }

  return data;
}

// Create or retrieve the anonymous student ID.
async function ensureStudent() {
  const existingId = localStorage.getItem(STUDENT_STORAGE_KEY);

  if (existingId) {
    return existingId;
  }

  if (!studentInitializationPromise) {
    studentInitializationPromise = apiRequest("/api/students", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        display_name: "Student",
      }),
    })
      .then((data) => {
        const id = data.student?.student_id || data.student_id;

        if (!id) {
          throw new Error(
            "Student ID was not returned by the backend."
          );
        }

        localStorage.setItem(STUDENT_STORAGE_KEY, id);

        return id;
      })
      .catch((error) => {
        studentInitializationPromise = null;
        throw error;
      });
  }

  return studentInitializationPromise;
}

function StudyAssistant() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);

  const [studentId, setStudentId] = useState(null);
  const [conversationId, setConversationId] = useState(null);

  const [conversations, setConversations] = useState([]);

  const [isLoading, setIsLoading] = useState(false);
  const [isInitializing, setIsInitializing] = useState(true);
  const [initializationError, setInitializationError] = useState("");

  const messagesEndRef = useRef(null);

  const welcomeMessage = {
    role: "assistant",
    text: "Namaste! 👋 I'm VidyaSathi. Ask me anything about your engineering subjects.",
    visuals: [],
    sources: [],
  };

  // Keep conversation ID synchronized with localStorage.
  function selectConversationId(id) {
    setConversationId(id);

    if (id) {
      localStorage.setItem(CONVERSATION_STORAGE_KEY, id);
    } else {
      localStorage.removeItem(CONVERSATION_STORAGE_KEY);
    }
  }

  // Load all conversations belonging to the student.
  async function loadConversationList(id) {
    if (!id) return [];

    const data = await apiRequest(
      `/api/history/${encodeURIComponent(id)}`
    );

    const history = data.conversations || [];

    setConversations(history);

    return history;
  }

  // Fetch messages for a particular conversation.
  async function loadConversation(id, selectedConversationId) {
    const data = await apiRequest(
      `/api/history/${encodeURIComponent(id)}/${encodeURIComponent(
        selectedConversationId
      )}`
    );

    const restoredMessages = (data.messages || []).map((message) => ({
      role: message.role,
      text: message.content || "",
      sources: [],
      visuals: message.visuals || [],
    }));

    return restoredMessages;
  }

  // Initialize student and restore previous conversation.
  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const id = await ensureStudent();

        if (!active) return;

        setStudentId(id);

        window.dispatchEvent(
          new CustomEvent("vidyasathi:student-ready", {
            detail: { studentId: id },
          })
        );

        const history = await loadConversationList(id);

        if (!active) return;

        const savedId = localStorage.getItem(
          CONVERSATION_STORAGE_KEY
        );

        const selected = history.find(
          (item) => item.conversation_id === savedId
        );

        if (selected) {
          const restoredMessages = await loadConversation(
            id,
            selected.conversation_id
          );

          if (!active) return;

          setMessages(
            restoredMessages.length > 0
              ? restoredMessages
              : [welcomeMessage]
          );

          setConversationId(selected.conversation_id);
        } else {
          selectConversationId(null);
          setMessages([welcomeMessage]);
        }
      } catch (error) {
        console.error("Chat initialization failed:", error);

        if (active) {
          setInitializationError(error.message);
          setMessages([welcomeMessage]);
        }
      } finally {
        if (active) {
          setIsInitializing(false);
        }
      }
    }

    initialize();

    return () => {
      active = false;
    };
  }, []);

  // Open a conversation selected from the Sidebar.
  useEffect(() => {
    let active = true;

    async function handleOpenConversation(event) {
      const selectedId = event.detail?.conversationId;

      if (!selectedId || !studentId) return;

      try {
        setIsLoading(true);
        setInitializationError("");

        const restoredMessages = await loadConversation(
          studentId,
          selectedId
        );

        if (!active) return;

        setMessages(
          restoredMessages.length > 0
            ? restoredMessages
            : [welcomeMessage]
        );

        selectConversationId(selectedId);
      } catch (error) {
        console.error("Could not load conversation:", error);

        if (active) {
          setInitializationError(error.message);
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    window.addEventListener(
      "vidyasathi:open-conversation",
      handleOpenConversation
    );

    return () => {
      active = false;

      window.removeEventListener(
        "vidyasathi:open-conversation",
        handleOpenConversation
      );
    };
  }, [studentId]);

  // Handle conversation deletion from Sidebar.
  useEffect(() => {
    function handleConversationDeleted(event) {
      const deletedId = event.detail?.conversationId;

      if (deletedId && deletedId === conversationId) {
        selectConversationId(null);
        setMessages([welcomeMessage]);
        setInitializationError("");
      }
    }

    window.addEventListener(
      "vidyasathi:conversation-deleted",
      handleConversationDeleted
    );

    return () => {
      window.removeEventListener(
        "vidyasathi:conversation-deleted",
        handleConversationDeleted
      );
    };
  }, [conversationId]);

  // Start a fresh conversation without deleting old history.
  function handleNewChat() {
    selectConversationId(null);
    setMessages([welcomeMessage]);
    setQuestion("");
    setInitializationError("");
  }

  // Send student question to Agentic RAG backend.
  async function handleSend(event) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (
      !trimmedQuestion ||
      isLoading ||
      isInitializing ||
      !studentId
    ) {
      return;
    }

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        text: trimmedQuestion,
        sources: [],
        visuals: [],
      },
    ]);

    setQuestion("");
    setIsLoading(true);
    setInitializationError("");

    try {
      const data = await apiRequest("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          student_id: studentId,
          question: trimmedQuestion,
          conversation_id: conversationId || null,
        }),
      });

      if (!data.conversation_id) {
        throw new Error(
          "The backend did not return a conversation ID."
        );
      }

      // Save the returned conversation ID.
      selectConversationId(data.conversation_id);

      // Display the generated answer.
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: data.answer || "No answer returned.",
          status: data.status,
          sources: data.sources || [],
          visuals: data.visuals || [],
        },
      ]);

      // Refresh conversation history.
      await loadConversationList(studentId);

      // Notify Sidebar that history has changed.
      window.dispatchEvent(
        new CustomEvent("vidyasathi:history-updated")
      );
    } catch (error) {
      console.error("Chat request failed:", error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: `Error: ${error.message}`,
          sources: [],
          visuals: [],
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  // Scroll automatically to the newest message.
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages]);

  return (
    <div className="study-assistant">
      <header className="assistant-header">
        <p className="assistant-label">VIDYASATHI AI</p>

        <h1>AI Study Assistant</h1>

        <p>
          Understand concepts, solve problems, and prepare for IOE exams.
        </p>
      </header>

      <section className="chat-container">
        {/* Chat toolbar */}
        <div className="chat-toolbar">
          <div>
            <strong>Study Conversation</strong>

            <p>
              {conversations.length} saved conversation(s)
            </p>
          </div>

          <button
            type="button"
            onClick={handleNewChat}
            disabled={isLoading || isInitializing}
          >
            + New Chat
          </button>
        </div>

        {/* Chat messages */}
        <div className="chat-messages">
          {isInitializing && (
            <div className="chat-message assistant">
              <strong>VidyaSathi</strong>
              <p>Initializing your student session...</p>
            </div>
          )}

          {initializationError && (
            <div className="chat-message assistant">
              <strong>Session Error</strong>
              <p>{initializationError}</p>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`chat-message ${message.role}`}
            >
              <strong>
                {message.role === "user" ? "You" : "VidyaSathi"}
              </strong>

              <div className="message-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {message.text}
                </ReactMarkdown>
              </div>

              {/* Academic sources */}
              {message.role === "assistant" &&
                message.sources?.length > 0 && (
                  <div className="message-sources">
                    <strong>Sources:</strong>

                    <ul>
                      {message.sources.map((source, i) => (
                        <li key={i}>
                          {source.document ||
                            source.source ||
                            "Academic document"}

                          {source.page != null
                            ? ` — Page ${source.page}`
                            : ""}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

              {/* Original PDF visuals */}
              {message.role === "assistant" &&
                message.visuals?.length > 0 && (
                  <div className="message-visuals">
                    <h3>
                      Related diagrams from academic materials
                    </h3>

                    {message.visuals.map((visual) => (
                      <div
                        className="visual-card"
                        key={visual.image_id}
                      >
                        <img
                          src={visual.image_url}
                          alt={`Academic diagram from ${
                            visual.source || "PDF document"
                          }`}
                          className="academic-visual"
                          loading="lazy"
                        />

                        <div className="visual-caption">
                          <p>
                            <strong>Source:</strong>{" "}
                            {visual.source}
                          </p>

                          <p>
                            <strong>Page:</strong>{" "}
                            {visual.page ?? "Not available"}
                          </p>

                          {visual.subject && (
                            <p>
                              <strong>Subject:</strong>{" "}
                              {visual.subject}
                            </p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
            </div>
          ))}

          {isLoading && (
            <div className="chat-message assistant">
              <strong>VidyaSathi</strong>

              <p>
                Searching academic documents and generating an answer...
              </p>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Question input */}
        <form
          className="chat-input-area"
          onSubmit={handleSend}
        >
          <input
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask an engineering question..."
            aria-label="Your question"
            disabled={
              isLoading ||
              isInitializing ||
              !studentId
            }
          />

          <button
            type="submit"
            disabled={
              isLoading ||
              isInitializing ||
              !studentId ||
              !question.trim()
            }
          >
            {isLoading ? "Sending..." : "Send ↑"}
          </button>
        </form>

        <p className="chat-disclaimer">
          Powered by VidyaSathi Agentic RAG.
        </p>
      </section>
    </div>
  );
}

export default StudyAssistant;

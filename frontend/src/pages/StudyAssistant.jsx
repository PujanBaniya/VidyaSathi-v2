
import { useEffect, useRef, useState } from "react";
import "./StudyAssistant.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const STUDENT_STORAGE_KEY = "vidyasathi_student_id";
const CONVERSATION_STORAGE_KEY = "vidyasathi_conversation_id";

const API_BASE_URL = "";

// Prevent duplicate student creation during React StrictMode remounts.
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

// Remove Markdown formatting before text-to-speech.
function cleanTextForSpeech(text) {
  return String(text || "")
    .replace(/```[\s\S]*?```/g, " Code block omitted. ")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, "$1")
    .replace(/#{1,6}\s/g, "")
    .replace(/(\*\*|__)(.*?)\1/g, "$2")
    .replace(/(\*|_)(.*?)\1/g, "$2")
    .replace(/^\s*[-*+]\s/gm, "")
    .replace(/^\s*\d+\.\s/gm, "")
    .replace(/\|/g, " ")
    .replace(/^\s*[-:]{3,}\s*$/gm, "")
    .replace(/\s+/g, " ")
    .trim();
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

  // Voice states.
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voiceOutputEnabled, setVoiceOutputEnabled] = useState(true);
  const [voiceError, setVoiceError] = useState("");

  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);
  const utteranceRef = useRef(null);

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

  // Stop speech recognition.
  function stopListening() {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch (error) {
        console.debug("Recognition already stopped.", error);
      }
    }

    setIsListening(false);
  }

  // Stop text-to-speech.
  function stopSpeaking() {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }

    utteranceRef.current = null;
    setIsSpeaking(false);
  }

  // Start speech recognition and convert spoken question into text.
  function handleVoiceInput() {
    const SpeechRecognition =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setVoiceError(
        "Speech recognition is not supported in this browser. Please use Chrome or Edge."
      );
      return;
    }

    if (isListening) {
      stopListening();
      return;
    }

    if (isLoading || isInitializing || !studentId) {
      return;
    }

    setVoiceError("");

    // Stop previous recognition instance if present.
    if (recognitionRef.current) {
      try {
        recognitionRef.current.abort();
      } catch (error) {
        console.debug("Previous recognition stopped.", error);
      }
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-US";
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      setIsListening(true);
      setVoiceError("");
    };

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .filter((result) => result.isFinal)
        .map((result) => result[0].transcript)
        .join(" ")
        .trim();

      if (transcript) {
        setQuestion((previous) =>
          previous.trim()
            ? `${previous.trim()} ${transcript}`
            : transcript
        );
      }
    };

    recognition.onerror = (event) => {
      console.error("Speech recognition error:", event.error);

      if (event.error === "not-allowed") {
        setVoiceError(
          "Microphone permission denied. Please allow microphone access in your browser."
        );
      } else if (event.error === "no-speech") {
        setVoiceError(
          "No speech detected. Please try speaking again."
        );
      } else if (
        event.error !== "aborted" &&
        event.error !== "audio-capture"
      ) {
        setVoiceError(
          "Voice recognition failed. Please try again."
        );
      } else if (event.error === "audio-capture") {
        setVoiceError(
          "No microphone was detected. Please check your microphone."
        );
      }

      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;

    try {
      recognition.start();
    } catch (error) {
      console.error("Could not start microphone:", error);
      setIsListening(false);
      setVoiceError(
        "Could not start microphone. Please try again."
      );
    }
  }

  // Read an answer aloud.
  function speakAnswer(text) {
    if (!("speechSynthesis" in window)) {
      setVoiceError(
        "Text-to-speech is not supported in this browser."
      );
      return;
    }

    const cleanText = cleanTextForSpeech(text);

    if (!cleanText) return;

    setVoiceError("");

    // Cancel previous speech before starting another answer.
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(cleanText);

    utterance.lang = "en-US";
    utterance.rate = 0.95;
    utterance.pitch = 1;
    utterance.volume = 1;

    utterance.onstart = () => {
      setIsSpeaking(true);
    };

    utterance.onend = () => {
      setIsSpeaking(false);
      utteranceRef.current = null;
    };

    utterance.onerror = (event) => {
      console.error("Text-to-speech error:", event.error);
      setIsSpeaking(false);
      utteranceRef.current = null;
    };

    utteranceRef.current = utterance;

    window.speechSynthesis.speak(utterance);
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

      stopSpeaking();
      stopListening();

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
        stopSpeaking();
        stopListening();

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

  // Stop browser speech when the component is unmounted.
  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch (error) {
          console.debug("Recognition cleanup:", error);
        }
      }

      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // Start a fresh conversation without deleting old history.
  function handleNewChat() {
    stopSpeaking();
    stopListening();

    selectConversationId(null);
    setMessages([welcomeMessage]);
    setQuestion("");
    setInitializationError("");
    setVoiceError("");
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

    stopListening();
    stopSpeaking();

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
    setVoiceError("");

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

      const answer = data.answer || "No answer returned.";

      // Display the generated answer.
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: answer,
          status: data.status,
          sources: data.sources || [],
          visuals: data.visuals || [],
        },
      ]);

      // Automatically read the answer aloud when voice is enabled.
      if (voiceOutputEnabled && data.answer) {
        speakAnswer(data.answer);
      }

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
          <div className="chat-toolbar-info">
            <strong>Study Conversation</strong>

            <p>
              {conversations.length} saved conversation(s)
            </p>
          </div>

          <div className="chat-toolbar-actions">
            <button
              type="button"
              onClick={handleNewChat}
              disabled={isLoading || isInitializing}
              className="new-chat-button"
            >
              + New Chat
            </button>

            <button
              type="button"
              className={`voice-toggle ${
                voiceOutputEnabled ? "enabled" : ""
              }`}
              onClick={() => {
                if (voiceOutputEnabled) {
                  stopSpeaking();
                }

                setVoiceOutputEnabled((previous) => !previous);
              }}
              title="Enable or disable automatic voice answers"
            >
              {voiceOutputEnabled
                ? "🔊 Voice ON"
                : "🔇 Voice OFF"}
            </button>

            {isSpeaking && (
              <button
                type="button"
                className="voice-stop"
                onClick={stopSpeaking}
              >
                ⏹ Stop
              </button>
            )}
          </div>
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

              {/* Replay assistant answer */}
              {message.role === "assistant" &&
                message.text &&
                !message.text.startsWith("Error:") && (
                  <div className="message-voice-controls">
                    <button
                      type="button"
                      onClick={() => speakAnswer(message.text)}
                      title="Read this answer aloud"
                    >
                      🔊 Listen
                    </button>
                  </div>
                )}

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

        {/* Voice error */}
        {voiceError && (
          <p className="voice-error" role="alert">
            {voiceError}
          </p>
        )}

        {/* Question input */}
        <form
          className="chat-input-area"
          onSubmit={handleSend}
        >
          <input
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder={
              isListening
                ? "Listening... Speak your question"
                : "Ask an engineering question or use the microphone..."
            }
            aria-label="Your question"
            disabled={
              isLoading ||
              isInitializing ||
              !studentId
            }
          />

          <button
            type="button"
            className={`mic-button ${
              isListening ? "listening" : ""
            }`}
            onClick={handleVoiceInput}
            disabled={
              isLoading ||
              isInitializing ||
              !studentId
            }
            title={
              isListening
                ? "Stop recording"
                : "Ask using voice"
            }
            aria-label={
              isListening
                ? "Stop voice recording"
                : "Start voice recording"
            }
          >
            {isListening ? "⏹" : "🎤"}
          </button>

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

        {isListening && (
          <p className="voice-status">
            🎤 Listening... Speak your question.
          </p>
        )}

        {isSpeaking && (
          <p className="voice-speaking-status">
            🔊 VidyaSathi is speaking...
          </p>
        )}

        <p className="chat-disclaimer">
          Powered by VidyaSathi Agentic RAG.
        </p>
      </section>
    </div>
  );
}

export default StudyAssistant;

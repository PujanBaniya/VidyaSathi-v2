
// import { useCallback, useEffect, useState } from "react";
// import { NavLink, useNavigate, useLocation } from "react-router-dom";
// import "./Sidebar.css";

// const STUDENT_STORAGE_KEY = "vidyasathi_student_id";
// const CONVERSATION_STORAGE_KEY = "vidyasathi_conversation_id";

// function getErrorMessage(data) {
//   if (typeof data?.detail === "string") return data.detail;
//   if (data?.detail) return JSON.stringify(data.detail);
//   if (data?.message) return data.message;

//   return "Something went wrong.";
// }

// function Sidebar() {
//   const navigate = useNavigate();
//   const location = useLocation();

//   const [studentId, setStudentId] = useState(
//     () => localStorage.getItem(STUDENT_STORAGE_KEY)
//   );

//   const [conversations, setConversations] = useState([]);
//   const [historyError, setHistoryError] = useState("");
//   const [deletingId, setDeletingId] = useState(null);

//   // Load conversation history from backend.
//   const loadHistory = useCallback(async (id) => {
//     if (!id) return;

//     try {
//       const response = await fetch(
//         `/api/history/${encodeURIComponent(id)}`
//       );

//       const data = await response.json().catch(() => ({}));

//       if (!response.ok) {
//         throw new Error(getErrorMessage(data));
//       }

//       setConversations(data.conversations || []);
//       setHistoryError("");
//     } catch (error) {
//       console.error("Sidebar history error:", error);
//       setHistoryError(error.message);
//     }
//   }, []);

//   // Initialize history and listen for updates.
//   useEffect(() => {
//     const existingId = localStorage.getItem(STUDENT_STORAGE_KEY);

//     if (existingId) {
//       setStudentId(existingId);
//       loadHistory(existingId);
//     }

//     function handleStudentReady(event) {
//       const id = event.detail?.studentId;

//       if (id) {
//         setStudentId(id);
//         loadHistory(id);
//       }
//     }

//     function handleHistoryUpdate() {
//       const id = localStorage.getItem(STUDENT_STORAGE_KEY);

//       if (id) {
//         loadHistory(id);
//       }
//     }

//     window.addEventListener(
//       "vidyasathi:student-ready",
//       handleStudentReady
//     );

//     window.addEventListener(
//       "vidyasathi:history-updated",
//       handleHistoryUpdate
//     );

//     return () => {
//       window.removeEventListener(
//         "vidyasathi:student-ready",
//         handleStudentReady
//       );

//       window.removeEventListener(
//         "vidyasathi:history-updated",
//         handleHistoryUpdate
//       );
//     };
//   }, [loadHistory]);

//   // Open a saved conversation.
//   function openConversation(selectedConversationId) {
//     if (!selectedConversationId) return;

//     // Save selected conversation so StudyAssistant can restore it.
//     localStorage.setItem(
//       CONVERSATION_STORAGE_KEY,
//       selectedConversationId
//     );

//     if (location.pathname === "/study-assistant") {
//       // StudyAssistant is already mounted. Send it the selection event.
//       window.dispatchEvent(
//         new CustomEvent("vidyasathi:open-conversation", {
//           detail: {
//             conversationId: selectedConversationId,
//           },
//         })
//       );
//     } else {
//       // Navigate first. StudyAssistant will read the saved ID on initialization.
//       navigate("/study-assistant");
//     }
//   }

//   // Delete a conversation.
//   async function handleDelete(event, conversationId) {
//     event.stopPropagation();

//     if (!studentId || !conversationId || deletingId) return;

//     const confirmed = window.confirm(
//       "Delete this conversation permanently?"
//     );

//     if (!confirmed) return;

//     setDeletingId(conversationId);

//     try {
//       const response = await fetch(
//         `/api/history/${encodeURIComponent(studentId)}/${encodeURIComponent(conversationId)}`,
//         {
//           method: "DELETE",
//         }
//       );

//       const data = await response.json().catch(() => ({}));

//       if (!response.ok) {
//         throw new Error(getErrorMessage(data));
//       }

//       // Remove deleted conversation from Sidebar.
//       setConversations((previous) =>
//         previous.filter(
//           (item) => item.conversation_id !== conversationId
//         )
//       );

//       // If the deleted conversation is currently open,
//       // clear it from localStorage and reset the chat.
//       const currentConversationId = localStorage.getItem(
//         CONVERSATION_STORAGE_KEY
//       );

//       if (currentConversationId === conversationId) {
//         localStorage.removeItem(CONVERSATION_STORAGE_KEY);

//         window.dispatchEvent(
//           new CustomEvent("vidyasathi:conversation-deleted", {
//             detail: { conversationId },
//           })
//         );
//       }
//     } catch (error) {
//       console.error("Delete conversation error:", error);
//       window.alert(error.message);
//     } finally {
//       setDeletingId(null);
//     }
//   }

//   return (
//     <aside className="sidebar">
//       <h2 className="logo">
//         VidyaSathi<span>.</span>
//       </h2>

//       <p className="menu-label">MENU</p>

//       <nav>
//         <NavLink
//           to="/"
//           end
//           className={({ isActive }) =>
//             `nav-link ${isActive ? "active" : ""}`
//           }
//         >
//           🏠 Dashboard
//         </NavLink>

//         <NavLink
//           to="/study-assistant"
//           className={({ isActive }) =>
//             `nav-link ${isActive ? "active" : ""}`
//           }
//         >
//           🤖 AI Study Assistant
//         </NavLink>

//         <a className="nav-link" href="/#papers">
//           📄 Past Questions
//         </a>

//         <NavLink
//           to="/quiz-practice"
//           className={({ isActive }) =>
//             `nav-link ${isActive ? "active" : ""}`
//           }
//         >
//           🎤 AI Viva Practice
//         </NavLink>

//         <NavLink
//           to="/dashboard"
//           end
//           className={({ isActive }) =>
//             `nav-link ${isActive ? "active" : ""}`
//           }
//         >
//           📊 Student Dashboard
//         </NavLink>

//         <NavLink
//           to="/dashboard#progress"
//           className={({ isActive }) =>
//             `nav-link ${
//               isActive && location.hash === "#progress"
//                 ? "active"
//                 : ""
//             }`
//           }
//         >
//           📈 My Progress
//         </NavLink>
//       </nav>

//       {/* Saved conversation history */}
//       <div className="chat-history-sidebar">
//         <p className="menu-label">RECENT CONVERSATIONS</p>

//         {!studentId && (
//           <p className="history-empty">
//             Open Study Assistant to initialize your session.
//           </p>
//         )}

//         {historyError && (
//           <p className="history-empty">
//             {historyError}
//           </p>
//         )}

//         {studentId &&
//           conversations.length === 0 &&
//           !historyError && (
//             <p className="history-empty">
//               No conversations yet.
//             </p>
//           )}

//         {conversations.map((conversation) => (
//           <div
//             key={conversation.conversation_id}
//             className="history-item"
//           >
//             <button
//               type="button"
//               className="history-open"
//               onClick={() =>
//                 openConversation(conversation.conversation_id)
//               }
//               title={conversation.title || "New conversation"}
//             >
//               💬 {conversation.title || "New conversation"}
//             </button>

//             <button
//               type="button"
//               className="history-delete"
//               onClick={(event) =>
//                 handleDelete(event, conversation.conversation_id)
//               }
//               disabled={deletingId !== null}
//               title="Delete conversation"
//               aria-label="Delete conversation"
//             >
//               {deletingId === conversation.conversation_id
//                 ? "..."
//                 : "×"}
//             </button>
//           </div>
//         ))}
//       </div>

//       <div className="sidebar-bottom">
//         <p>Built for engineering students</p>
//         <strong>IOE / TU Edition</strong>
//       </div>
//     </aside>
//   );
// }

// export default Sidebar;
// ================================================


import { useCallback, useEffect, useState } from "react";
import { NavLink, useNavigate, useLocation } from "react-router-dom";
import "./Sidebar.css";

const STUDENT_STORAGE_KEY = "vidyasathi_student_id";
const CONVERSATION_STORAGE_KEY = "vidyasathi_conversation_id";

function getErrorMessage(data) {
  if (typeof data?.detail === "string") return data.detail;
  if (data?.detail) return JSON.stringify(data.detail);
  if (data?.message) return data.message;

  return "Something went wrong.";
}

function Sidebar() {
  const navigate = useNavigate();
  const location = useLocation();

  const [studentId, setStudentId] = useState(
    () => localStorage.getItem(STUDENT_STORAGE_KEY)
  );

  const [conversations, setConversations] = useState([]);
  const [historyError, setHistoryError] = useState("");
  const [deletingId, setDeletingId] = useState(null);

  // Load saved conversations.
  const loadHistory = useCallback(async (id) => {
    if (!id) return;

    try {
      const response = await fetch(
        `/api/history/${encodeURIComponent(id)}`
      );

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setConversations(data.conversations || []);
      setHistoryError("");
    } catch (error) {
      console.error("Sidebar history error:", error);
      setHistoryError(error.message);
    }
  }, []);

  // Initialize student history and listen for updates.
  useEffect(() => {
    const existingId = localStorage.getItem(STUDENT_STORAGE_KEY);

    if (existingId) {
      setStudentId(existingId);
      loadHistory(existingId);
    }

    function handleStudentReady(event) {
      const id = event.detail?.studentId;

      if (id) {
        setStudentId(id);
        loadHistory(id);
      }
    }

    function handleHistoryUpdate() {
      const id = localStorage.getItem(STUDENT_STORAGE_KEY);

      if (id) loadHistory(id);
    }

    window.addEventListener(
      "vidyasathi:student-ready",
      handleStudentReady
    );

    window.addEventListener(
      "vidyasathi:history-updated",
      handleHistoryUpdate
    );

    return () => {
      window.removeEventListener(
        "vidyasathi:student-ready",
        handleStudentReady
      );

      window.removeEventListener(
        "vidyasathi:history-updated",
        handleHistoryUpdate
      );
    };
  }, [loadHistory]);

  // Scroll to the requested section after route navigation.
  useEffect(() => {
    if (!location.hash) return;

    const timer = window.setTimeout(() => {
      const sectionId = decodeURIComponent(
        location.hash.substring(1)
      );

      document.getElementById(sectionId)?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 100);

    return () => window.clearTimeout(timer);
  }, [location.pathname, location.hash]);

  // Open a saved conversation.
  function openConversation(conversationId) {
    if (!conversationId) return;

    localStorage.setItem(
      CONVERSATION_STORAGE_KEY,
      conversationId
    );

    if (location.pathname === "/study-assistant") {
      window.dispatchEvent(
        new CustomEvent("vidyasathi:open-conversation", {
          detail: { conversationId },
        })
      );
    } else {
      navigate("/study-assistant");
    }
  }

  // Delete a saved conversation.
  async function handleDelete(event, conversationId) {
    event.stopPropagation();

    if (!studentId || !conversationId || deletingId) return;

    const confirmed = window.confirm(
      "Delete this conversation permanently?"
    );

    if (!confirmed) return;

    setDeletingId(conversationId);

    try {
      const response = await fetch(
        `/api/history/${encodeURIComponent(studentId)}/${encodeURIComponent(conversationId)}`,
        { method: "DELETE" }
      );

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setConversations((previous) =>
        previous.filter(
          (item) => item.conversation_id !== conversationId
        )
      );

      const currentConversationId = localStorage.getItem(
        CONVERSATION_STORAGE_KEY
      );

      if (currentConversationId === conversationId) {
        localStorage.removeItem(CONVERSATION_STORAGE_KEY);

        window.dispatchEvent(
          new CustomEvent("vidyasathi:conversation-deleted", {
            detail: { conversationId },
          })
        );
      }
    } catch (error) {
      console.error("Delete conversation error:", error);
      window.alert(error.message);
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <aside className="sidebar">
      <h2 className="logo">
        VidyaSathi<span>.</span>
      </h2>

      <p className="menu-label">MENU</p>

      <nav>
        {/* Home */}
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🏠 Dashboard
        </NavLink>

        {/* Study Assistant */}
        <NavLink
          to="/study-assistant"
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🤖 AI Study Assistant
        </NavLink>

        {/* Past Questions section on Home page */}
        <NavLink
          to="https://digitalnce.com/ioe_questions/?p=question"
          className={() =>
            `nav-link ${
              location.pathname === "/" &&
              location.hash === "#papers"
                ? "active"
                : ""
            }`
          }
        >
          📄 Past Questions
        </NavLink>

        {/* Quiz Practice */}
        <NavLink
          to="/quiz-practice"
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🎯 Quiz Practice
        </NavLink>

        {/* Student Dashboard */}
        <NavLink
          to="/dashboard"
          end
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          📈 Student Progress
        </NavLink>

        {/* Progress section on Student Dashboard */}
        {/* <NavLink
          to="/dashboard#progress"
          className={() =>
            `nav-link ${
              location.pathname === "/dashboard" &&
              location.hash === "#progress"
                ? "active"
                : ""
            }`
          }
        >
          📈 My Progress
        </NavLink> */}
      </nav>

      {/* Saved conversation history */}
      <div className="chat-history-sidebar">
        <p className="menu-label">RECENT CONVERSATIONS</p>

        {!studentId && (
          <p className="history-empty">
            Open Study Assistant to initialize your session.
          </p>
        )}

        {historyError && (
          <p className="history-empty">{historyError}</p>
        )}

        {studentId &&
          conversations.length === 0 &&
          !historyError && (
            <p className="history-empty">
              No conversations yet.
            </p>
          )}

        {conversations.map((conversation) => (
          <div
            key={conversation.conversation_id}
            className="history-item"
          >
            <button
              type="button"
              className="history-open"
              onClick={() =>
                openConversation(conversation.conversation_id)
              }
              title={conversation.title || "New conversation"}
            >
              💬 {conversation.title || "New conversation"}
            </button>

            <button
              type="button"
              className="history-delete"
              onClick={(event) =>
                handleDelete(event, conversation.conversation_id)
              }
              disabled={deletingId !== null}
              title="Delete conversation"
              aria-label="Delete conversation"
            >
              {deletingId === conversation.conversation_id
                ? "..."
                : "×"}
            </button>
          </div>
        ))}
      </div>

      <div className="sidebar-bottom">
        <p>Built for engineering students</p>
        <strong>IOE / TU Edition</strong>
      </div>
    </aside>
  );
}

export default Sidebar;

// import { useState } from "react";
// import "./StudyAssistant.css";
// import ReactMarkdown from "react-markdown";
// import remarkGfm from "remark-gfm";

// function StudyAssistant() {
//   const [question, setQuestion] = useState("");
//   const [isLoading, setIsLoading] = useState(false);
//   const [messages, setMessages] = useState([
//     {
//       role: "assistant",
//       text: "Namaste! 👋 I'm VidyaSathi. Ask me anything about your engineering subjects.",
//     },
//   ]);

//   async function handleSend(event) {
//     event.preventDefault();

//     const trimmedQuestion = question.trim();

//     if (!trimmedQuestion || isLoading) {
//       return;
//     }

//     setMessages((previousMessages) => [
//       ...previousMessages,
//       { role: "user", text: trimmedQuestion },
//     ]);

//     setQuestion("");
//     setIsLoading(true);

//     try {
//       const response = await fetch("http://localhost:5000/api/ai/chat", {
//         method: "POST",
//         headers: {
//           "Content-Type": "application/json",
//         },
//         body: JSON.stringify({
//           question: trimmedQuestion,
//         }),
//       });

//       const data = await response.json();

//       if (!response.ok) {
//         throw new Error(data.message || "Something went wrong.");
//       }

//       setMessages((previousMessages) => [
//         ...previousMessages,
//         { role: "assistant", text: data.reply },
//       ]);
//     } catch (error) {
//       setMessages((previousMessages) => [
//         ...previousMessages,
//         {
//           role: "assistant",
//           text: `Error: ${error.message}. Check that your backend is running.`,
//         },
//       ]);
//     } finally {
//       setIsLoading(false);
//     }
//   }

//   return (
//     <div className="study-assistant">
//       <header className="assistant-header">
//         <p className="assistant-label">VIDYASATHI AI</p>
//         <h1>AI Study Assistant</h1>
//         <p>Understand concepts, solve problems, and prepare for IOE exams.</p>
//       </header>

//       <section className="chat-container">
//         <div className="chat-messages">
//           {messages.map((message, index) => (
//             <div key={index} className={`chat-message ${message.role}`}>
//               <strong>{message.role === "user" ? "You" : "VidyaSathi"}</strong>
//               <div className="message-content">
//                 <ReactMarkdown remarkPlugins={[remarkGfm]}>
//                   {message.text}
//                 </ReactMarkdown>
//               </div>
//             </div>
//           ))}

//           {isLoading && (
//             <div className="chat-message assistant">
//               <strong>VidyaSathi</strong>
//               <p>Connecting to the server...</p>
//             </div>
//           )}
//         </div>

//         <form className="chat-input-area" onSubmit={handleSend}>
//           <input
//             type="text"
//             value={question}
//             onChange={(event) => setQuestion(event.target.value)}
//             placeholder="Ask an engineering question..."
//             aria-label="Your question"
//             disabled={isLoading}
//           />

//           <button type="submit" disabled={isLoading}>
//             {isLoading ? "Sending..." : "Send ↑"}
//           </button>
//         </form>

//         <p className="chat-disclaimer">Connected to the VidyaSathi backend.</p>
//       </section>
//     </div>
//   );
// }

// export default StudyAssistant;

import { useState } from "react";
import "./StudyAssistant.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function StudyAssistant() {
  const [question, setQuestion] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Namaste! 👋 I'm VidyaSathi. Ask me anything about your engineering subjects.",
    },
  ]);

  async function handleSend(event) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || isLoading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", text: trimmedQuestion },
    ]);

    setQuestion("");
    setIsLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: trimmedQuestion,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || "Unable to get an answer."
        );
      }

      const answer =
        data.answer ||
        data.reply ||
        "The backend returned no answer.";

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: answer,
          status: data.status,
          sources: data.sources || [],
        },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: `Error: ${error.message}. Please check that the FastAPI backend is running.`,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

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
        <div className="chat-messages">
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

              {message.role === "assistant" &&
                message.sources?.length > 0 && (
                  <div className="message-sources">
                    <strong>Sources:</strong>
                    <ul>
                      {message.sources.map((source, sourceIndex) => (
                        <li key={sourceIndex}>
                          {typeof source === "string"
                            ? source
                            : `${source.source || source.filename || "Document"}${
                                source.page ? ` — Page ${source.page}` : ""
                              }`}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
            </div>
          ))}

          {isLoading && (
            <div className="chat-message assistant">
              <strong>VidyaSathi</strong>
              <p>Searching academic documents and generating an answer...</p>
            </div>
          )}
        </div>

        <form className="chat-input-area" onSubmit={handleSend}>
          <input
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask an engineering question..."
            aria-label="Your question"
            disabled={isLoading}
          />

          <button type="submit" disabled={isLoading || !question.trim()}>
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

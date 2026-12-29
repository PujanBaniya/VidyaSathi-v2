
import { NavLink } from "react-router-dom";

function Sidebar() {
  return (
    <aside className="sidebar">
      <h2 className="logo">
        VidyaSathi<span>.</span>
      </h2>

      <p className="menu-label">MENU</p>

      <nav>
        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🏠 Dashboard
        </NavLink>

        <NavLink
          to="/study-assistant"
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🤖 AI Study Assistant
        </NavLink>

        <a className="nav-link" href="/#papers">
          📄 Past Questions
        </a>

        <NavLink
          to="/quiz-practice"
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          🎤 AI Viva Practice
        </NavLink>

        <NavLink
          to="/dashboard"
          end
          className={({ isActive }) =>
            `nav-link ${isActive ? "active" : ""}`
          }
        >
          📊 Student Dashboard
        </NavLink>

        <NavLink
          to="/dashboard#progress"
          className={({ isActive }) =>
            `nav-link ${
              isActive && window.location.hash === "#progress"
                ? "active"
                : ""
            }`
          }
        >
          📈 My Progress
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <p>Built for engineering students</p>
        <strong>IOE / TU Edition</strong>
      </div>
    </aside>
  );
}

export default Sidebar;

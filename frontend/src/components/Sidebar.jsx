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
          className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
          to="/"
          end
        >
          🏠 Dashboard
        </NavLink>

        <NavLink
          className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
          to="/study-assistant"
        >
          🤖 AI Study Assistant
        </NavLink>

        <a className="nav-link" href="#papers">
          📄 Past Questions
        </a>

        {/* <a className="nav-link" href="#viva">
          🎤 AI Viva Practice
        </a> */}

        {/* <a className="nav-link" href="#progress">
          📊 My Progress
        </a> */}
        <NavLink
        to="/quiz-practice"
        className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
      >
        🎤 AI Viva Practice
      </NavLink>
      </nav>

      <NavLink
        to = "/dashboard"
        className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
      >
        📊 Student Dashboard
      </NavLink>

      <div className="sidebar-bottom">
        <p>Built for engineering students</p>
        <strong>IOE / TU Edition</strong>
      </div>
    </aside>
  );
}

export default Sidebar;

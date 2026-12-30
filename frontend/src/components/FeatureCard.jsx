// function FeatureCard({ icon, title, description, color, linkText, id }) {
//   return (
//     <article className="feature-card" id={id}>
//       <div className={`feature-icon ${color}`}>{icon}</div>

//       <h3>{title}</h3>

//       <p>{description}</p>

//       <span>{linkText} →</span>
//     </article>
//   );
// }

// export default FeatureCard;
// ===========================================

import { Link } from "react-router-dom";
import "./FeatureCard.css";

function FeatureCard({ icon, title, description, linkText, to }) {
  return (
    <Link to={to} className="feature-card-link">
      <div className="feature-card">
        <div className="feature-icon">{icon}</div>

        <h3>{title}</h3>

        <p>{description}</p>

        <span className="feature-link">
          {linkText} →
        </span>
      </div>
    </Link>
  );
}

export default FeatureCard;

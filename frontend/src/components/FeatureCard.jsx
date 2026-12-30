
import { Link } from "react-router-dom";
import "./FeatureCard.css";

function FeatureCard({
  icon,
  title,
  description,
  color,
  linkText,
  to,
}) {
  return (
    <Link to={to || "/"} className="feature-card-link">
      <article className="feature-card">
        <div className={`feature-icon ${color || ""}`}>
          {icon}
        </div>

        <h3>{title}</h3>

        <p>{description}</p>

        <span className="feature-link">
          {linkText} →
        </span>
      </article>
    </Link>
  );
}

export default FeatureCard;

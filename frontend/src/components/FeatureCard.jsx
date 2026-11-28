function FeatureCard({ icon, title, description, color, linkText, id }) {
  return (
    <article className="feature-card" id={id}>
      <div className={`feature-icon ${color}`}>{icon}</div>

      <h3>{title}</h3>

      <p>{description}</p>

      <span>{linkText} →</span>
    </article>
  );
}

export default FeatureCard;

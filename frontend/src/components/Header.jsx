function Header({ title, subtitle }) {
  return (
    <header className="topbar">
      <div>
        <p className="eyebrow">YOUR PERSONAL STUDY SPACE</p>
        <h1>{title}</h1>
        <p className="subtitle">{subtitle}</p>
      </div>

      <div className="profile">S</div>
    </header>
  );
}

export default Header;

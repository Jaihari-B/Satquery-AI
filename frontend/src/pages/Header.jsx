import { useTheme } from "../context/ThemeContext.jsx";
import "./Header.css";

export default function Header() {
  const { theme, toggleTheme } = useTheme();
  return (
    <header className="site-header">
      <div className="site-header__brand">
        <span className="site-header__logo">◎</span>
        <div>
          <h1>SatQuery AI</h1>
          <p>Agentic satellite image query answering</p>
        </div>
      </div>
      <nav className="site-header__nav">
        <a href="#workspace">Workspace</a>
        <a href="#how-it-works">How it works</a>
        <button type="button" className="site-header__theme" onClick={toggleTheme}>
          {theme === "light" ? "Dark mode" : "Light mode"}
        </button>
      </nav>
    </header>
  );
}

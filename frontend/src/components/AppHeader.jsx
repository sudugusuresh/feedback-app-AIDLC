import { NavLink } from 'react-router';
import '../styles/AppHeader.css';

const markCurrent = ({ isActive }) => (isActive ? 'is-current' : undefined);

/** The app name and the two page links. NavLink sets aria-current="page" on the current one. */
export default function AppHeader() {
  return (
    <header className="app-header">
      <div className="app-header-content">
        <span className="app-name">Product Feedback</span>
        <nav aria-label="Main">
          <NavLink to="/feedback" end className={markCurrent} data-testid="header-feedback-link">
            Give feedback
          </NavLink>
          <NavLink to="/analytics" end className={markCurrent} data-testid="header-analytics-link">
            Analytics
          </NavLink>
        </nav>
      </div>
    </header>
  );
}

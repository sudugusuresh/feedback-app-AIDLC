import { useEffect, useRef } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router';
import AppHeader from './components/AppHeader.jsx';
import AnalyticsDashboard from './pages/AnalyticsDashboard.jsx';
import FeedbackForm from './pages/FeedbackForm.jsx';
import NotFoundPage from './pages/NotFoundPage.jsx';

/** Sets the tab title of a page. */
function TitledPage({ title, children }) {
  useEffect(() => {
    document.title = `${title} - Product Feedback`;
  }, [title]);
  return children;
}

/**
 * Moves focus to the main area when a page change removed the focused element, so keyboard
 * users keep their place. The first page, also when "/" leads to it, leaves focus alone.
 */
function useFocusAfterPageChange(mainRef) {
  const { pathname } = useLocation();
  const shownPath = useRef(null);

  useEffect(() => {
    if (pathname === '/') return;
    const isPageChange = shownPath.current !== null && shownPath.current !== pathname;
    shownPath.current = pathname;
    const isFocusLost = document.activeElement === null || document.activeElement === document.body;
    if (isPageChange && isFocusLost) mainRef.current.focus();
  }, [pathname, mainRef]);
}

/** The header, the skip link and the page addresses. */
export default function App() {
  const mainRef = useRef(null);
  useFocusAfterPageChange(mainRef);

  // Focus is moved here, not by the browser, so "#main" never becomes part of the address.
  const skipToMain = (event) => {
    event.preventDefault();
    mainRef.current.focus();
  };

  return (
    <>
      <a className="skip-link" href="#main" onClick={skipToMain} data-testid="skip-link">
        Skip to main content
      </a>
      <AppHeader />
      <main id="main" ref={mainRef} tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Navigate to="/feedback" replace />} />
          <Route
            path="/feedback"
            element={
              <TitledPage title="Give feedback">
                <FeedbackForm />
              </TitledPage>
            }
          />
          <Route
            path="/analytics"
            element={
              <TitledPage title="Feedback analytics">
                <AnalyticsDashboard />
              </TitledPage>
            }
          />
          <Route
            path="*"
            element={
              <TitledPage title="Page not found">
                <NotFoundPage />
              </TitledPage>
            }
          />
        </Routes>
      </main>
    </>
  );
}

import { lazy, Suspense } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import ErrorBoundary from "./components/ErrorBoundary";
import ProtectedRoute from "./routes/ProtectedRoute";
import ProfileRoute from "./routes/ProfileRoute";
import Layout from "./routes/Layout";
import NotFound from "./routes/NotFound";
import LoginPage from "./features/auth/LoginPage";
import ProfilesPage from "./features/profiles/ProfilesPage";
import HomePage from "./features/home/HomePage";
import LibraryPage from "./features/library/LibraryPage";
import DiscoverPage from "./features/discover/DiscoverPage";
import SearchPage from "./features/search/SearchPage";
import LibraryDetailPage from "./features/details/LibraryDetailPage";
import TmdbDetailPage from "./features/details/TmdbDetailPage";

// video.js is heavy: only load it when someone actually watches.
const WatchPage = lazy(() => import("./features/watch/WatchPage"));

/** Error boundary around each route; resets when the URL changes. */
function Guarded({ children }) {
  const { pathname } = useLocation();
  return <ErrorBoundary resetKey={pathname}>{children}</ErrorBoundary>;
}

export default function App() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <Guarded>
            <LoginPage />
          </Guarded>
        }
      />
      <Route element={<ProtectedRoute />}>
        <Route
          path="/profiles"
          element={
            <Guarded>
              <ProfilesPage />
            </Guarded>
          }
        />
        <Route element={<ProfileRoute />}>
          <Route
            path="/watch/movie/:id"
            element={
              <Guarded>
                <Suspense fallback={null}>
                  <WatchPage kind="movie" />
                </Suspense>
              </Guarded>
            }
          />
          <Route
            path="/watch/episode/:id"
            element={
              <Guarded>
                <Suspense fallback={null}>
                  <WatchPage kind="episode" />
                </Suspense>
              </Guarded>
            }
          />
          <Route element={<Layout />}>
            <Route
              path="/"
              element={
                <Guarded>
                  <HomePage />
                </Guarded>
              }
            />
            <Route
              path="/library"
              element={
                <Guarded>
                  <LibraryPage />
                </Guarded>
              }
            />
            <Route
              path="/discover"
              element={
                <Guarded>
                  <DiscoverPage />
                </Guarded>
              }
            />
            <Route
              path="/search"
              element={
                <Guarded>
                  <SearchPage />
                </Guarded>
              }
            />
            <Route
              path="/movie/:id"
              element={
                <Guarded>
                  <LibraryDetailPage type="movie" />
                </Guarded>
              }
            />
            <Route
              path="/series/:id"
              element={
                <Guarded>
                  <LibraryDetailPage type="series" />
                </Guarded>
              }
            />
            <Route
              path="/tmdb/movie/:tmdbId"
              element={
                <Guarded>
                  <TmdbDetailPage type="movie" />
                </Guarded>
              }
            />
            <Route
              path="/tmdb/tv/:tmdbId"
              element={
                <Guarded>
                  <TmdbDetailPage type="tv" />
                </Guarded>
              }
            />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

// The front end's start. It talks only to the app's own routes (same origin):
// add JSON routes to app/main.py, such as /api/..., and fetch them here.
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

function App() {
  const [about, setAbout] = useState(null);
  useEffect(() => {
    fetch("/.well-known/nexpatch-app")
      .then((response) => response.json())
      .then(setAbout);
  }, []);
  return (
    <>
      <h1>{document.title}</h1>
      <p className="muted">{about ? `${about.name} ${about.version}` : "…"}</p>
    </>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

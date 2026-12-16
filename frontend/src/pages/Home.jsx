import { useState } from "react";
import UploadPanel from "../components/UploadPanel.jsx";
import QuestionBox from "../components/QuestionBox.jsx";
import ResultCard from "../components/ResultCard.jsx";
import TraceViewer from "../components/TraceViewer.jsx";
import { submitQuery } from "../api/client.js";
import "./Home.css";

const STAGES = [
  { title: "Validate", text: "Checks image count, sensor type, size and georeferencing before any model runs." },
  { title: "Route", text: "A controller picks the right specialist for the question from a fixed registry." },
  { title: "Compute", text: "Numbers come from tools that measure the imagery, not from a language model." },
  { title: "Audit", text: "Every answer ships with a confidence score, overlay and a step-by-step trace." },
];

export default function Home() {
  const [entries, setEntries] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const canSubmit = entries.length > 0 && question.trim().length > 0;

  const handleSubmit = async () => {
    setLoading(true);
    setResult(null);
    const response = await submitQuery(question.trim(), entries);
    setResult(response);
    setLoading(false);
  };

  return (
    <div className="home">
      <section className="home__hero">
        <div className="home__hero-text">
          <h2>Ask plain-English questions about satellite imagery</h2>
          <p>Every answer is backed by computed evidence, a confidence score and an auditable trace.</p>
        </div>
      </section>

      <section id="workspace" className="home__workspace">
        <div className="home__column home__column--inputs">
          <div className="home__card">
            <UploadPanel entries={entries} onChange={setEntries} />
          </div>
          <div className="home__card">
            <QuestionBox
              question={question}
              onChange={setQuestion}
              onSubmit={handleSubmit}
              loading={loading}
              canSubmit={canSubmit}
            />
          </div>
        </div>
        <div className="home__column home__column--results">
          <div className="home__card">
            {loading ? (
              <div className="home__loading">
                <span className="home__spinner" />
                <p>Running the pipeline…</p>
              </div>
            ) : (
              <ResultCard result={result} />
            )}
          </div>
          {result && result.trace && (
            <div className="home__card">
              <TraceViewer trace={result.trace} />
            </div>
          )}
        </div>
      </section>

      <section id="how-it-works" className="home__stages">
        {STAGES.map((stage, index) => (
          <article key={stage.title} className="home__stage">
            <span className="home__stage-number">{index + 1}</span>
            <h3>{stage.title}</h3>
            <p>{stage.text}</p>
          </article>
        ))}
      </section>
    </div>
  );
}

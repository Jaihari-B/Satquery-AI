import { useState } from "react";
import "./TraceViewer.css";

const STEP_LABELS = {
  load_inputs: "Load inputs",
  classify_intent: "Classify intent",
  validate_inputs: "Validate inputs",
  run_tool: "Run specialist tool",
};

export default function TraceViewer({ trace }) {
  const [open, setOpen] = useState(null);

  if (!trace) return null;

  return (
    <section className="trace-viewer">
      <div className="trace-viewer__top">
        <h2>Audit trace</h2>
        <code>{trace.trace_id}</code>
      </div>
      <ol className="trace-viewer__steps">
        {trace.steps.map((step, index) => (
          <li key={step.name} className={`trace-viewer__step trace-viewer__step--${step.status}`}>
            <button type="button" onClick={() => setOpen(open === index ? null : index)}>
              <span className="trace-viewer__dot" />
              <span className="trace-viewer__name">{STEP_LABELS[step.name] || step.name}</span>
              <span className="trace-viewer__time">{step.duration_ms} ms</span>
            </button>
            {open === index && (
              <pre>{JSON.stringify({ inputs: step.inputs, outputs: step.outputs, error: step.error }, null, 2)}</pre>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

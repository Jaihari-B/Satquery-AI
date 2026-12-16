import "./QuestionBox.css";

const EXAMPLES = [
  "What changed between the two dates?",
  "How much has built-up area increased?",
  "Extract the built-up area and water bodies",
  "Describe this image",
];

export default function QuestionBox({ question, onChange, onSubmit, loading, canSubmit }) {
  return (
    <section className="question-box">
      <h2>2. Ask a question</h2>
      <textarea
        rows={3}
        value={question}
        placeholder="Ask anything about the uploaded images…"
        onChange={(event) => onChange(event.target.value)}
      />
      <div className="question-box__chips">
        {EXAMPLES.map((example) => (
          <button key={example} type="button" onClick={() => onChange(example)}>
            {example}
          </button>
        ))}
      </div>
      <button type="button" className="question-box__submit" disabled={!canSubmit || loading} onClick={onSubmit}>
        {loading ? "Analysing…" : "Analyse"}
      </button>
    </section>
  );
}

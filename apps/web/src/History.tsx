import { useEffect, useRef, useState, type ReactNode } from "react";
import { ArrowRight, History as HistoryIcon, RotateCcw, X } from "lucide-react";
import { snapshot, type Act, type State } from "./api";
import { differences } from "./graph";

type DialogProps = {
  title: string;
  children: ReactNode;
  close: () => void;
  wide?: boolean;
};

export function Dialog({ title, children, close, wide }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} aria-label={title} className={wide ? "wide" : ""}
    onCancel={e => { e.preventDefault(); close(); }}>
    <div className="row spread modal-heading">
      <h2>{title}</h2>
      <button className="icon-button" aria-label="Close" onClick={close}><X /></button>
    </div>
    {children}
  </dialog>;
}

function format(value: unknown) {
  if (value === undefined) return "Absent";
  return typeof value === "string" && value ? value : JSON.stringify(value, null, 2);
}

function Diff({ from, to }: { from: State; to: State }) {
  const changes = differences(from, to);
  return <>
    <h3 className="row">Revision {from.revision} <ArrowRight /> Revision {to.revision}</h3>
    {!changes.length && <p className="muted">No changes to project content.</p>}
    {changes.map(({ field, before, after }, i) =>
      <div key={i} className="change">
        <strong>{field}</strong>
        <div className="comparison">
          <pre className="before"><span>Before</span>{format(before)}</pre>
          <pre className="after"><span>After</span>{format(after)}</pre>
        </div>
      </div>)}
  </>;
}

type Event = { revision: number; actor: string; at: string; reason: string };
type HistoryProps = { state: State; act: Act; close: () => void; busy: boolean };

export function History({ state, act, close, busy }: HistoryProps) {
  const events: Event[] = [...state.history].sort((a, b) => b.revision - a.revision);
  const [revision, setRevision] = useState(events.find(e => e.revision < state.revision)?.revision ?? state.revision);
  const [prior, setPrior] = useState<State>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setError("");
    setPrior(null);
    if (state.revision === revision) {
      setPrior(state);
    } else {
      snapshot(state.id, revision)
        .then(value => { if (!cancelled) setPrior(value); })
        .catch(err => { if (!cancelled) setError(err.message); });
    }
    return () => { cancelled = true; };
  }, [state, revision]);

  return <Dialog title="Revision history" close={close} wide>
    <div className="history-grid">
      <div className="timeline stack">
        {events.map(event =>
          <button key={event.revision} aria-label={`Revision ${event.revision}`}
            aria-pressed={revision === event.revision}
            onClick={() => { setRevision(event.revision); setReason(""); }}>
            <strong className="row"><HistoryIcon /> Revision {event.revision}
              {event.revision === state.revision && <span className="badge">Current</span>}
            </strong>
            {event.reason}
            <small>{event.actor} · {new Date(event.at).toLocaleString()}</small>
          </button>)}
      </div>
      <div className="stack detail">
        {error && <p className="error" role="alert">{error}</p>}
        {!prior && !error && <p>Loading revision…</p>}
        {prior && <>
          {prior.revision === state.revision
            ? <h3>Current revision {revision}</h3>
            : <Diff from={prior} to={state} />}
          <details><summary>Saved data at revision {revision}</summary>
            <pre>{JSON.stringify(prior, null, 2)}</pre>
          </details>
        </>}
      </div>
    </div>
    {revision !== state.revision &&
      <form className="restore" onSubmit={async e => {
        e.preventDefault();
        if (await act("restore", { revision, reason: reason.trim() })) close();
        else setError("Restore was unsuccessful. Review the latest changes before trying again.");
      }}>
        <label>Reason for restore
          <input value={reason} onChange={e => setReason(e.target.value)} required maxLength={240} />
        </label>
        <button className="primary" disabled={busy || prior?.revision !== revision || !reason.trim()}>
          <RotateCcw /> Restore as new revision
        </button>
      </form>}
  </Dialog>;
}

export type Conflict = { current: State; proposal?: unknown };

export function ConflictReview({ base, conflict, close, refresh }: {
  base: State; conflict: Conflict; close: () => void; refresh: () => void;
}) {
  return <Dialog title="Review newer changes" close={close} wide>
    <p>Someone saved a newer revision. Your changes have not been applied.</p>
    {conflict.proposal !== undefined && <details open>
      <summary>Your proposed change</summary>
      <pre>{JSON.stringify(conflict.proposal, null, 2)}</pre>
    </details>}
    <Diff from={base} to={conflict.current} />
    <footer className="row modal-actions">
      <button onClick={close}>Keep editing</button>
      <button onClick={refresh} className="primary">Load latest revision</button>
    </footer>
  </Dialog>;
}

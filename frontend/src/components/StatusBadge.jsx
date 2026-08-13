const CLASSES = {
  "termine": "badge badge-done",
  "erreur": "badge badge-error",
  "en attente": "badge badge-pending",
};

export default function StatusBadge({ status }) {
  const className = CLASSES[status] || "badge badge-running";
  const label = status === "termine" ? "terminé" : status;
  return <span className={className}>{label}</span>;
}
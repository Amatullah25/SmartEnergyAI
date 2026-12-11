
export default function PageHeader({ title, description, eyebrow }) {
  return (
    <header className="page-header">
      <div>
        {eyebrow && <div className="section-label">{eyebrow}</div>}
        <h1 className="page-title">{title}</h1>
        {description && (
          <p className="page-description">{description}</p>
        )}
      </div>
    </header>
  );
}

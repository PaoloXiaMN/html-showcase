"""Styles specific to flowing documents. Slides share cards, tables and confidentiality badges."""

HEADER = """.page {
  max-width: 1040px;
  margin: 0 auto;
  padding: 28px 28px 48px;
}

/* Executive Masthead */
.hero {
  background-color: var(--hero-bg);
  background-image:
    radial-gradient(620px 260px at 88% -8%, rgba(var(--accent-rgb), 0.18), transparent 68%),
    radial-gradient(420px 220px at 8% 108%, rgba(var(--secondary-rgb), 0.14), transparent 68%),
    radial-gradient(rgba(255, 255, 255, 0.065) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 22px 22px;
  color: var(--hero-ink);
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 28px rgba(7, 11, 20, 0.16);
  padding: 28px 32px 26px;
  margin-bottom: 20px;
  position: relative;
  overflow: hidden;
}
.hero::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, var(--accent) 0%, var(--secondary) 100%);
}
.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  font-size:13px;
  color: var(--hero-muted);
}
.hero-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}
.hero-logo {
  height: 26px;
  width: auto;
  max-width: 150px;
  object-fit: contain;
  flex-shrink: 0;
}
.hero-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.12);
  color: var(--hero-ink);
  font-weight: 600;
  font-size:12.5px;
  letter-spacing: 0.05em;
}
"""

TITLE = """.hero h1 {
  font-size:25px;
  line-height: 1.28;
  font-weight: 700;
  letter-spacing: -0.015em;
  margin-bottom: 6px;
}
.hero-sub {
  font-size:14px;
  color: var(--hero-muted);
  max-width: 820px;
  line-height: 1.5;
}

"""

SECTIONS = """/* Section Architecture */
.section {
  margin-bottom: 22px;
}
.section-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  padding-bottom: 7px;
  border-bottom: 1.5px solid var(--border-strong);
  break-after: avoid;
  page-break-after: avoid;
}
.section-title-wrap {
  display: flex;
  align-items: baseline;
  gap: 10px;
}
.section-index {
  font-family: var(--font-mono);
  font-size:13px;
  font-weight: 700;
  color: var(--accent-ink);
  letter-spacing: 0.06em;
}
.section-title {
  font-size:16.5px;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.01em;
}
.section-sub {
  font-size:13.5px;
  color: var(--muted);
}

"""

FOOTER = """/* Document Footer */
.doc-footer {
  margin-top: 26px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  font-size:12.5px;
  color: var(--muted);
}

"""

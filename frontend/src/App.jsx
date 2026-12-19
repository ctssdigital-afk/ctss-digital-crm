import { useState } from "react";
import { Link, NavLink, Route, Routes } from "react-router-dom";
import {
  ArrowDown,
  ArrowRight,
  Check,
  Flower2,
  Leaf,
  Menu,
  Sprout,
  Waves,
  X,
} from "lucide-react";

const services = [
  {
    title: "Lawn Mowing",
    description: "A crisp, even cut and tidy edges keep your lawn looking its best, week after week.",
    icon: Leaf,
    number: "01",
  },
  {
    title: "Sprinkler Installation",
    description: "Smart, dependable watering systems designed around your yard and its needs.",
    icon: Waves,
    number: "02",
  },
  {
    title: "Landscaping",
    description: "Thoughtful planting and outdoor details that make coming home feel even better.",
    icon: Flower2,
    number: "03",
  },
];

function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = () => setMenuOpen(false);

  return (
    <header className="site-header">
      <div className="nav-shell">
        <Link className="brand" to="/" onClick={closeMenu} aria-label="Chinni Lawn & Sprinkler Services home">
          <span className="brand-mark"><Sprout size={22} strokeWidth={1.8} /></span>
          <span className="brand-copy"><strong>Chinni</strong><small>Lawn &amp; Sprinkler Services</small></span>
        </Link>
        <button
          className="menu-toggle"
          type="button"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen(!menuOpen)}
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
        <nav className={menuOpen ? "main-nav is-open" : "main-nav"} aria-label="Main navigation">
          <NavLink to="/" end onClick={closeMenu}>Home</NavLink>
          <NavLink to="/about" onClick={closeMenu}>About</NavLink>
          <NavLink to="/services" onClick={closeMenu}>Services</NavLink>
          <Link className="nav-cta" to="/contact" onClick={closeMenu}>
            Let&apos;s talk <ArrowRight size={16} />
          </Link>
        </nav>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="site-footer">
      <Link className="brand footer-brand" to="/">
        <span className="brand-mark"><Sprout size={21} /></span>
        <span className="brand-copy"><strong>Chinni</strong><small>Lawn &amp; Sprinkler Services</small></span>
      </Link>
      <span>Good things grow here.</span>
      <span>© {new Date().getFullYear()} Chinni Lawn &amp; Sprinkler Services</span>
    </footer>
  );
}

function Home() {
  return (
    <>
      <main>
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow"><span /> Your neighborhood lawn care team</p>
            <h1>A little more<br />room to <em>grow.</em></h1>
            <p className="hero-lede">
              We make it easy to love your outdoor space—with reliable lawn care,
              thoughtful landscaping, and service that feels personal.
            </p>
            <div className="hero-actions">
              <Link className="button button-dark" to="/contact">Tell us what you need <ArrowRight size={17} /></Link>
              <Link className="text-link" to="/services">Explore services <ArrowDown size={15} /></Link>
            </div>
            <div className="hero-note">
              <span className="note-line" />
              <span>Thoughtful care for the place you call home.</span>
            </div>
          </div>
          <div className="hero-art" role="img" aria-label="Illustrated green garden with a cared-for lawn">
            <div className="sun" />
            <div className="art-hill art-hill-back" />
            <div className="art-hill art-hill-front" />
            <div className="garden-house">
              <div className="house-roof" />
              <div className="house-body"><span className="house-window" /><span className="house-door" /></div>
            </div>
            <div className="plant plant-one"><i /><i /><i /><b /></div>
            <div className="plant plant-two"><i /><i /><i /><b /></div>
            <div className="plant plant-three"><i /><i /><i /><b /></div>
            <div className="flower flower-one"><i /><i /><i /><i /><b /></div>
            <div className="flower flower-two"><i /><i /><i /><i /><b /></div>
            <div className="art-caption"><span>01</span> A calmer kind of curb appeal</div>
            <div className="art-stamp"><Sprout size={22} /><span>GROW<br />WITH US</span></div>
          </div>
        </section>

        <section className="intro-band">
          <p>More than a tidy lawn.</p>
          <h2>We help your outdoor space<br /><em>feel like yours.</em></h2>
          <Link className="text-link" to="/about">Get to know us <ArrowRight size={15} /></Link>
        </section>

        <section className="home-services">
          <div className="section-heading">
            <div><p className="eyebrow">What we do</p><h2>Care that starts<br />at the <em>roots.</em></h2></div>
            <Link className="text-link" to="/services">All services <ArrowRight size={15} /></Link>
          </div>
          <ServiceCards />
        </section>
      </main>
      <Footer />
    </>
  );
}

function About() {
  return (
    <>
      <main className="inner-page">
        <section className="page-intro about-intro">
          <p className="eyebrow"><span /> A little about us</p>
          <h1>Rooted in care.<br /><em>Made for home.</em></h1>
          <p className="page-lede">
            At Chinni Lawn &amp; Sprinkler Services, we believe a well-cared-for yard can make everyday life
            a little brighter. We bring dependable service and a personal touch to
            the outdoor spaces our neighbors enjoy.
          </p>
        </section>
        <section className="about-panel">
          <div className="about-illustration"><Sprout size={72} strokeWidth={1} /><span>GROWING<br />TOGETHER</span></div>
          <div>
            <p className="eyebrow">Our approach</p>
            <h2>Good work.<br /><em>Good neighbors.</em></h2>
            <p>
              We’re a small business that cares about the details—from the first
              conversation to the final pass across your lawn. Tell us what matters
              to you, and we’ll help make your outdoor space feel welcoming.
            </p>
            <p className="edit-note">This company description is placeholder copy—edit it to tell your own story.</p>
            <Link className="button button-dark" to="/contact">Meet your lawn care team <ArrowRight size={17} /></Link>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}

function ServiceCards() {
  return (
    <div className="service-grid">
      {services.map(({ title, description, icon: Icon, number }) => (
        <article className="service-card" key={title}>
          <div className="service-card-top"><span>{number}</span><Icon size={28} strokeWidth={1.5} /></div>
          <h3>{title}</h3>
          <p>{description}</p>
          <Link to="/contact" aria-label={`Ask us about ${title}`}><ArrowRight size={18} /></Link>
        </article>
      ))}
    </div>
  );
}

function Services() {
  return (
    <>
      <main className="inner-page">
        <section className="page-intro">
          <p className="eyebrow"><span /> A good place to start</p>
          <h1>Outdoor care,<br /><em>made simple.</em></h1>
          <p className="page-lede">From a neat weekly mow to a whole new garden, we’ll help you make more of the space outside your door.</p>
        </section>
        <section className="services-page-section">
          <ServiceCards />
        </section>
        <section className="service-prompt">
          <div><p className="eyebrow">Have something else in mind?</p><h2>Let’s talk about <em>your yard.</em></h2></div>
          <Link className="button button-light" to="/contact">Get in touch <ArrowRight size={17} /></Link>
        </section>
      </main>
      <Footer />
    </>
  );
}

function Contact() {
  const [form, setForm] = useState({ name: "", address: "", email: "", phone: "", service_request: "" });
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const apiUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

  function updateField(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function submitForm(event) {
    event.preventDefault();
    setError("");
    if (![form.name, form.address, form.service_request].every((value) => value.trim())) {
      setError("Please complete each field before sending your request.");
      return;
    }
    const phoneDigits = form.phone.replace(/\D/g, "").length;
    if (phoneDigits < 7 || phoneDigits > 15) {
      setError("Please enter a valid phone number with 7 to 15 digits.");
      return;
    }
    setBusy(true);
    try {
      const response = await fetch(`${apiUrl}/contact`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          name: form.name.trim(),
          address: form.address.trim(),
          service_request: form.service_request.trim(),
        }),
      });
      if (!response.ok) {
        let detail = "Please check your information and try again.";
        try {
          const result = await response.json();
          if (typeof result.detail === "string" && response.status < 500) detail = result.detail;
        } catch {
          // Use the friendly default message when the server response isn't JSON.
        }
        throw new Error(detail);
      }
      setSubmitted(true);
    } catch (submitError) {
      setError(
        submitError instanceof TypeError
          ? "We couldn’t send your request just now. Please try again in a moment."
          : submitError.message,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <main className="inner-page contact-layout">
        <section className="contact-copy">
          <p className="eyebrow"><span /> Let’s get growing</p>
          <h1>Tell us about<br /><em>your place.</em></h1>
          <p className="page-lede">Share a few details and what you have in mind. We’ll be in touch during business hours.</p>
          <div className="contact-aside"><span className="aside-icon"><Sprout size={20} /></span><span>No pressure, just a friendly conversation.</span></div>
        </section>
        <section className="contact-form-wrap">
          {submitted ? (
            <div className="success-panel" role="status">
              <span className="success-icon"><Check size={26} /></span>
              <p className="eyebrow">All set</p>
              <h2>Thanks for reaching out.</h2>
              <p>Thank you! Your request for service has been received. A representative will reach out to you during business hours.</p>
              <Link className="text-link" to="/">Back to home <ArrowRight size={15} /></Link>
            </div>
          ) : (
            <form className="contact-form" onSubmit={submitForm}>
              <div className="form-heading"><span>01 / 01</span><p>Your details</p></div>
              <label>
                <span>Name</span>
                <input autoComplete="name" name="name" value={form.name} onChange={updateField} required maxLength={200} />
              </label>
              <label>
                <span>Address</span>
                <input autoComplete="street-address" name="address" value={form.address} onChange={updateField} required maxLength={500} />
              </label>
              <div className="field-row">
                <label>
                  <span>Email</span>
                  <input autoComplete="email" type="email" name="email" value={form.email} onChange={updateField} required maxLength={254} />
                </label>
                <label>
                  <span>Phone number</span>
                  <input autoComplete="tel" type="tel" name="phone" value={form.phone} onChange={updateField} required minLength={7} maxLength={30} pattern="[+()0-9. -]+" title="Use 7 to 15 digits, with optional spaces or punctuation." />
                </label>
              </div>
              <label>
                <span>What service would you like from us?</span>
                <textarea name="service_request" value={form.service_request} onChange={updateField} required minLength={1} maxLength={5000} rows={4} />
              </label>
              {error && <p className="form-error" role="alert">{error}</p>}
              <button className="button button-dark submit-button" type="submit" disabled={busy}>
                {busy ? "Sending your request…" : "Send your request"} <ArrowRight size={17} />
              </button>
              <p className="privacy-note">Your details are only used to respond to your request.</p>
            </form>
          )}
        </section>
      </main>
      <Footer />
    </>
  );
}

export default function App() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/services" element={<Services />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </>
  );
}

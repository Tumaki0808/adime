import { ArrowDown, ArrowUpRight } from "lucide-react";
import Navbar from "@/components/Navbar";
import { identity, systemStudies } from "@/lib/data";

export default function Home() {
  return (
    <div className="site-frame home-frame">
      <Navbar />
      <main className="home-main">
        <section aria-labelledby="home-title" className="home-hero" id="home">
          <div className="home-hero__content">
            <p className="home-eyebrow">ECE UNDERGRADUATE · IIIT HYDERABAD</p>
            <h1 id="home-title">I build useful software, with care.</h1>
            <p className="home-hero__intro">
              I&apos;m {identity.name}. I work across systems, interfaces, and
              applied AI, with a focus on making complex things feel clear.
            </p>
            <div className="home-hero__actions">
              <a className="home-button home-button--primary" href="#work">
                Selected work <ArrowDown aria-hidden="true" size={15} />
              </a>
              <a className="home-text-link" href="/phil">
                Meet Phil <ArrowUpRight aria-hidden="true" size={15} />
              </a>
            </div>
          </div>
          <div aria-hidden="true" className="home-hero__ornament">
            <span>∴</span>
          </div>
        </section>

        <section aria-labelledby="phil-feature-title" className="home-phil">
          <div aria-hidden="true" className="home-phil__mark">∴</div>
          <div className="home-phil__copy">
            <p className="home-eyebrow">A PERSONAL EXPERIMENT</p>
            <h2 id="phil-feature-title">Phil</h2>
            <p>
              A small language model trained from scratch on pre-1900 texts,
              built to explore how old ideas meet modern conversation.
            </p>
          </div>
          <a className="home-button home-button--outline" href="/phil">
            Chat with Phil <ArrowUpRight aria-hidden="true" size={15} />
          </a>
        </section>

        <section aria-labelledby="work-title" className="home-work" id="work">
          <div className="home-section-heading">
            <div>
              <p className="home-eyebrow">A FEW THINGS I&apos;VE MADE</p>
              <h2 id="work-title">Selected work</h2>
            </div>
            <span>{systemStudies.length} projects</span>
          </div>
          <div className="home-projects">
            {systemStudies.map((study) => (
              <article className="home-project" key={study.id}>
                <div className="home-project__meta">
                  <span>{study.category}</span>
                  <span>{study.year}</span>
                </div>
                <h3>{study.name}</h3>
                <p>{study.summary}</p>
              </article>
            ))}
          </div>
        </section>

        <section aria-labelledby="about-title" className="home-about" id="about">
          <div>
            <p className="home-eyebrow">A LITTLE ABOUT ME</p>
            <h2 id="about-title">Curious by default.</h2>
          </div>
          <p>
            I&apos;m a Electronics and Communication undergraduate at IIIT Hyderabad,
            interested in thoughtful tools, dependable systems, and the ideas
            behind them.
          </p>
        </section>

        <footer className="home-footer" id="contact">
          <span>© {identity.name} · {identity.location}</span>
          <div>
            <a href={identity.github} rel="noreferrer" target="_blank">
              GitHub ↗
            </a>
            <a href={identity.linkedIn} rel="noreferrer" target="_blank">
              LinkedIn ↗
            </a>
            <a href="/phil">Phil ↗</a>
          </div>
        </footer>
      </main>
    </div>
  );
}

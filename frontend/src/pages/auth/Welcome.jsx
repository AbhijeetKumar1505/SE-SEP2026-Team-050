import { Button, Container } from 'react-bootstrap'
import { Link } from 'react-router-dom'
import desk1024 from '../../assets/home/desk-1024.webp'
import desk640 from '../../assets/home/desk-640.webp'
import planning1024 from '../../assets/home/planning-1024.webp'
import planning640 from '../../assets/home/planning-640.webp'
import Brand, { BrandMark } from '../../components/Brand'
import Conversation from '../../components/Conversation'

// The public homepage (SCRUM-188). The hero shows what the platform is for, a student's problem and a
// mentor's next step, and uncovers once when the page opens. Everything below it stays still.
export default function Welcome() {
  return (
    <div className="home app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Container as="header" className="home-header">
        <Link to="/" className="text-decoration-none" aria-label="IITM BS Mentoring, home">
          <Brand />
        </Link>
        <nav aria-label="On this page">
          <a href="#how">How it works</a>
          <a href="#mentors">For mentors and IIC</a>
        </nav>
        <div className="home-actions">
          <Button as={Link} to="/login" variant="outline-secondary">
            Log in
          </Button>
          <Button as={Link} to="/signup" className="d-none d-sm-inline-flex">
            Get started
          </Button>
        </div>
      </Container>

      <main id="main" tabIndex={-1}>
        <Container className="hero">
          <div>
            <h1>Get guidance from graduates who have been where you are.</h1>
            <p className="hero-lede">
              Tell IIC what you’re stuck on, from choosing a career path to landing an internship. They match you with an IITM BS alumni
              mentor, and the platform keeps the mentorship moving.
            </p>
            <div className="hero-actions">
              <Button as={Link} to="/signup" size="lg">
                Get started
              </Button>
              <Button as={Link} to="/login" size="lg" variant="outline-secondary">
                Log in
              </Button>
            </div>
            <p className="hero-note">For IITM BS students on IIC’s roster. Mentors join by invitation from IIC.</p>
          </div>
          <Conversation
            reveal
            eager
            student={{
              text: 'I’ve finished Python and SQL. Should I aim for data engineering or analytics first?',
              meta: 'A student’s problem',
            }}
            mentor={{
              text: 'Start with one small pipeline project, then decide. Let’s set your first three steps.',
              meta: 'A mentor’s next step',
            }}
          />
        </Container>

        <section id="how" className="home-section" aria-labelledby="how-title">
          <Container className="home-split">
            <img
              className="home-photo"
              src={planning1024}
              srcSet={`${planning640} 640w, ${planning1024} 1024w`}
              sizes="(min-width: 992px) 520px, 92vw"
              width="1024"
              height="679"
              alt="Students planning together around a table covered in notes"
              loading="lazy"
              decoding="async"
            />
            <div>
              <h2 id="how-title">How it works</h2>
              <p className="text-muted">From the problem you’re stuck on to steady progress with a mentor.</p>
              <ol className="steps">
                <li>
                  <div>
                    <h3>Share what you’re stuck on</h3>
                    <p>
                      Describe your problem in your own words. The problem coach suggests topic tags and points out what a mentor would ask,
                      so IIC can match you well.
                    </p>
                  </div>
                </li>
                <li>
                  <div>
                    <h3>IIC matches you with a mentor</h3>
                    <p>
                      The platform recommends alumni who know your topics and have room for another student. An IIC coordinator checks the
                      match and assigns them.
                    </p>
                  </div>
                </li>
                <li>
                  <div>
                    <h3>Meet, and keep moving</h3>
                    <p>
                      Agree a goal and next steps, log your sessions, and share how it’s going every two weeks. If things stall, IIC notices
                      and steps in.
                    </p>
                  </div>
                </li>
              </ol>
            </div>
          </Container>
        </section>

        <section id="mentors" className="home-section pt-0" aria-label="For mentors and IIC">
          <Container className="audiences">
            <div className="audience mentors">
              <div>
                <h2>For alumni mentors</h2>
                <p className="text-muted">Help one or two students at a time, on your schedule.</p>
                <ul>
                  <li>Set the hours you’re free and the channel you prefer.</li>
                  <li>Accept or decline each request with the student’s problem in front of you.</li>
                  <li>Your activation link comes from IIC by email.</li>
                </ul>
              </div>
              <img
                src={desk1024}
                srcSet={`${desk640} 640w, ${desk1024} 1024w`}
                sizes="(min-width: 992px) 300px, 80vw"
                width="1024"
                height="683"
                alt="A laptop and a planner on a desk"
                loading="lazy"
                decoding="async"
              />
            </div>
            <div className="audience iic">
              <h2>For IIC coordinators</h2>
              <p>Run the programme from one place.</p>
              <ul>
                <li>One queue for new problems, with recommended mentors and why they fit.</li>
                <li>A monitoring view that flags inactive mentorships and overdue feedback.</li>
                <li>Reminders and escalations go out by themselves, every hour.</li>
              </ul>
            </div>
          </Container>
        </section>

        <section className="home-section pt-0" aria-label="Get started">
          <Container>
            <div className="home-cta">
              <h2>Your next step starts with a conversation.</h2>
              <Button as={Link} to="/signup" size="lg" variant="light">
                Get started
              </Button>
            </div>
          </Container>
        </section>
      </main>

      <Container as="footer" className="home-footer">
        <span className="d-inline-flex align-items-center gap-2">
          <BrandMark className="brand-mark" />
          <span>
            A student project for the IIT Madras BS Software Engineering course (Team 050), built for the Industry Interaction Cell.
          </span>
        </span>
        <p>Photos: public domain, via rawpixel.</p>
      </Container>
    </div>
  )
}

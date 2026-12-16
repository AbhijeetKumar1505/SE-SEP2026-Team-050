import desk1024 from '../assets/home/desk-1024.webp'
import desk640 from '../assets/home/desk-640.webp'
import hero1024 from '../assets/home/hero-students-1024.webp'
import hero640 from '../assets/home/hero-students-640.webp'

const PHOTOS = {
  students: { src: hero1024, srcSet: `${hero640} 640w, ${hero1024} 1024w`, width: 1024, height: 683 },
  desk: { src: desk1024, srcSet: `${desk640} 640w, ${desk1024} 1024w`, width: 1024, height: 683 },
}

// What the platform is for, as one picture: a photo shaped like a speech bubble, a student's problem
// (apricot) and a mentor's next step (sky). With `reveal`, the three uncover in turn with a mask, once,
// when the page opens; this is the homepage's only motion that plays by itself.
export default function Conversation({ photo = 'students', reveal = false, student, mentor, eager = false }) {
  const picture = PHOTOS[photo]
  const note = (side, delay) => ({
    className: `bubble-note from-${side}${reveal ? ' reveal-mask' : ''}`,
    style: reveal ? { '--reveal-delay': `${delay}ms` } : undefined,
  })
  return (
    <div className="bubble-stage">
      <div className={`bubble-photo ${reveal ? 'reveal-mask' : ''}`}>
        <img
          src={picture.src}
          srcSet={picture.srcSet}
          sizes="(min-width: 992px) 560px, 92vw"
          width={picture.width}
          height={picture.height}
          alt=""
          loading={eager ? 'eager' : 'lazy'}
          fetchPriority={eager ? 'high' : undefined}
          decoding="async"
        />
      </div>
      {student && (
        <div {...note('student', 140)}>
          <p>{student.text}</p>
          <span className="bubble-meta">{student.meta}</span>
        </div>
      )}
      {mentor && (
        <div {...note('mentor', 260)}>
          <p>{mentor.text}</p>
          <span className="bubble-meta">{mentor.meta}</span>
        </div>
      )}
    </div>
  )
}

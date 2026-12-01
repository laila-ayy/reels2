
import { useState } from 'react'
import './App.css'
import articles from './data/articles.json'

// Remove HTML tags and decode HTML entities from RSS descriptions.
function cleanDescription(html) {
  if (!html) return 'No description available for this article.'

  const doc = new DOMParser().parseFromString(html, 'text/html')

  return (doc.body.textContent || '')
    .replace(/\s+/g, ' ')
    .trim()
}

// Randomize the article order.
function shuffleArticles(items) {
  const shuffled = [...items]

  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]]
  }

  return shuffled
}

function App() {
  const [feed] = useState(() => shuffleArticles(articles))
  const [current, setCurrent] = useState(0)
  const [bookmarks, setBookmarks] = useState([])

  const article = feed[current]

  const isBookmarked = article
    ? bookmarks.includes(article.id)
    : false

  function nextInsight() {
    setCurrent((value) => (value + 1) % feed.length)
  }

  function previousInsight() {
    setCurrent((value) => (value - 1 + feed.length) % feed.length)
  }

  function toggleBookmark() {
    if (!article) return

    setBookmarks((old) =>
      isBookmarked
        ? old.filter((id) => id !== article.id)
        : [...old, article.id]
    )
  }

  if (!feed.length) {
    return <main className="app">No articles available yet.</main>
  }

  const description = cleanDescription(article.description)

  return (
    <main className="app">
      <header className="topbar">
        <div className="brand">reels<span>2</span></div>
        <div className="tagline">Knowledge, one scroll at a time.</div>
        <div className="profile">R</div>
      </header>

      <div className="feed-layout">
        <aside className="sidebar">
          <p className="side-label">EXPLORE</p>
          <button className="active">For you</button>
          <button>Technology</button>
          <button>AI & ML</button>
          <button>Development</button>
          <button>Systems</button>
          <button>Cybersecurity</button>

          <div className="sidebar-bottom">
            <p>Built for curious minds.</p>
            <small>Version 0.1</small>
          </div>
        </aside>

        <section className="feed">
          <div className="feed-heading">
            <div>
              <p className="eyebrow">YOUR DAILY KNOWLEDGE FEED</p>
              <h1>Explore ideas.</h1>
            </div>

            <span className="counter">
              {String(current + 1).padStart(2, '0')} / {String(feed.length).padStart(2, '0')}
            </span>
          </div>

          <article className="insight-card">
            <div className="card-top">
              <span className="category">DISCOVER</span>
              <span className="content-type">ARTICLE</span>
            </div>

            <div className="card-content">
              <p className="number">
                ARTICLE {String(current + 1).padStart(4, '0')}
              </p>

              <h2>{article.title}</h2>

              <p className="description">
                {description || 'No description available for this article.'}
              </p>

              <div className="takeaway">
                <span>CONTENT SOURCE</span>
                <p>{article.source}</p>
              </div>
            </div>

            <div className="card-bottom">
              <div className="source">
                <span className="source-dot"></span>
                <span>{article.source}</span>
              </div>

              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Read more ↗
              </a>
            </div>
          </article>

          <div className="feed-controls">
            <button onClick={previousInsight}>← Previous</button>

            <button className="bookmark" onClick={toggleBookmark}>
              {isBookmarked ? '★ Saved' : '☆ Save article'}
            </button>

            <button className="next" onClick={nextInsight}>
              Next insight →
            </button>
          </div>

          <p className="hint">
            Explore {feed.length} collected articles.
          </p>
        </section>

        <aside className="right-panel">
          <p className="side-label">YOUR SPACE</p>

          <div className="stat-card">
            <span>BOOKMARKED</span>
            <strong>{bookmarks.length}</strong>
            <small>Articles saved</small>
          </div>

          <div className="about-card">
            <span className="about-icon">✳</span>
            <h3>Stay curious.</h3>
            <p>Small discoveries. Bigger understanding. Every day.</p>
          </div>
        </aside>
      </div>
    </main>
  )
}

export default App

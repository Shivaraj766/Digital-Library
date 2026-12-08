import { BookOpen } from 'lucide-react';
import Navbar from '@/components/Navbar';
import LazyChittiRobo from '@/components/assistant/LazyChittiRobo';
import UniversitySelector from '@/app/UniversitySelector';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';

export default async function HomePage() {
  let signedIn = false;
  if (isSupabaseConfigured()) {
    try {
      const supabase = await createClient();
      const { data, error } = await supabase.auth.getClaims();
      signedIn = !error && Boolean(data?.claims?.sub);
    } catch {
      // Keep the public catalogue available if authentication is unavailable.
    }
  }

  return (
    <>
      <Navbar signedIn={signedIn} />
      <main className="homepage-root">
        <div className="homepage-bg" aria-hidden="true">
          <div className="bg-dot dot1" />
          <div className="bg-dot dot2" />
          <div className="bg-dot dot3" />
          <div className="bg-dot dot4" />
          <div className="bg-grid" />
        </div>

        <div className="chitti-robo-floating">
          <LazyChittiRobo showFloatingButton signedIn={signedIn} />
        </div>

        <div className="homepage-main">
          <div className="homepage-grid">
            <section className="homepage-info">
              <div className="homepage-header">
                <div className="navbar-logo-2">
                  <BookOpen className="homepage-logo-icon" aria-hidden="true" />
                </div>
                <div className="homepage-title-section">
                  <h1 className="homepage-title">
                    <span className="homepage-title-gradient">Digital Library</span>
                  </h1>
                </div>
              </div>
              <p className="homepage-desc">
                Access comprehensive study materials, syllabi, and resources for all JNTU universities.
                Your gateway to academic excellence.
              </p>
              <ul className="homepage-features">
                <li>Complete syllabus coverage for all branches</li>
                <li>Unit-wise study materials and resources</li>
                <li>Updated content for latest regulations</li>
              </ul>
            </section>
            <UniversitySelector />
          </div>
        </div>
      </main>
    </>
  );
}

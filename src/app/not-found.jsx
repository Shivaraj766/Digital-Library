import Link from 'next/link';

export default function NotFound() {
  return (
    <main className="notfound-root">
      <div className="notfound-center">
        <h1 className="notfound-title">404</h1>
        <p className="notfound-desc">Soonly Updating Brother</p>
        <Link href="/" className="notfound-link">Return to Home</Link>
      </div>
    </main>
  );
}

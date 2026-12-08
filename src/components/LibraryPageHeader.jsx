import Link from 'next/link';
import { BookOpen } from 'lucide-react';

export default function LibraryPageHeader({
  className,
  backButtonClassName,
  logoClassName = 'navbar-logo-header',
  onBack,
}) {
  return (
    <header className={className}>
      <button type="button" className={backButtonClassName} onClick={onBack} aria-label="Go back">
        ←
      </button>
      <Link className={logoClassName} href="/" aria-label="Digital Library home">
        <BookOpen className="w-6 h-6 text-cyan-400" aria-hidden="true" />
      </Link>
    </header>
  );
}

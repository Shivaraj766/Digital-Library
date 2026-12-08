import './globals.css';

export const metadata = {
  title: 'Digital Library',
  description: 'Syllabus and study materials for JNTU universities.',
  icons: { icon: '/universityIcon.svg' },
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

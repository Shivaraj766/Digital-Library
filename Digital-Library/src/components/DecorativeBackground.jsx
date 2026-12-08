export default function DecorativeBackground({ className, dotCount = 2 }) {
  return (
    <div className={className} aria-hidden="true">
      {Array.from({ length: dotCount }, (_, index) => (
        <div className={`bg-dot dot${index + 1}`} key={index} />
      ))}
    </div>
  );
}

import subjects from '@/app/subjects/all_subjects_data.json';

// Expose the same read-only source used by the website's all-subjects dialog.
export async function GET(request) {
  const university = request.nextUrl.searchParams.get('university')?.trim().toUpperCase();
  if (!university || university.length > 32) {
    return Response.json({ error: 'A university query parameter is required.' }, { status: 400 });
  }
  const entries = Object.hasOwn(subjects, university) ? subjects[university] : [];
  return Response.json({ university, subjects: entries }, {
    headers: { 'Cache-Control': 'public, max-age=300' },
  });
}

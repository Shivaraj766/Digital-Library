import { getHealthSummary } from '@/lib/syllabus-store';

export async function GET() {
  try {
    return Response.json(getHealthSummary(), {
      status: 200,
      headers: {
        'Cache-Control': 'no-store',
      },
    });
  } catch (error) {
    console.error('Health check failed:', error);
    return Response.json(
      {
        ok: false,
        status: 'unhealthy',
        timestamp: new Date().toISOString(),
        service: 'Digital Library API',
      },
      {
        status: 503,
        headers: {
          'Cache-Control': 'no-store',
        },
      },
    );
  }
}

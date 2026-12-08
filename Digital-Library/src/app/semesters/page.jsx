import { Suspense } from 'react';
import SemesterPage from './SemesterPage';
import RouteLoading from '@/app/route-loading';

export default function Page() {
  return <Suspense fallback={<RouteLoading />}><SemesterPage /></Suspense>;
}

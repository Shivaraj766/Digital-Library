import { Suspense } from 'react';
import SubjectPage from './SubjectPage';
import RouteLoading from '@/app/route-loading';

export default function Page() {
  return <Suspense fallback={<RouteLoading />}><SubjectPage /></Suspense>;
}

import { Suspense } from 'react';
import YearPage from './YearPage';
import RouteLoading from '@/app/route-loading';

export default function Page() {
  return <Suspense fallback={<RouteLoading />}><YearPage /></Suspense>;
}

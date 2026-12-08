import { Suspense } from 'react';
import UnitPage from './UnitPage';
import RouteLoading from '@/app/route-loading';

export default function Page() {
  return <Suspense fallback={<RouteLoading />}><UnitPage /></Suspense>;
}

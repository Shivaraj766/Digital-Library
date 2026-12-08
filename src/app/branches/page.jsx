import { Suspense } from 'react';
import BranchPage from './BranchPage';
import RouteLoading from '@/app/route-loading';

export default function Page() {
  return <Suspense fallback={<RouteLoading />}><BranchPage /></Suspense>;
}

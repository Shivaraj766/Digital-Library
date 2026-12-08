'use client';

import dynamic from 'next/dynamic';

const ChittiRobo = dynamic(() => import('@/components/assistant/ChittiRobo'), {
  ssr: false,
  loading: () => null,
});

export default function LazyChittiRobo(props) {
  return <ChittiRobo {...props} />;
}

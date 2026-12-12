import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { realtimeAPI } from '@/services/api';

type Props = {};

export default function CurrencyConverter(_: Props) {
  const [amount, setAmount] = useState(1);
  const [base, setBase] = useState('USD');
  const [target, setTarget] = useState('INR');
  const [result, setResult] = useState<number | null>(null);

  return (
    <div className="rounded-lg border p-4 bg-white">
      <div className="text-lg font-medium">Currency Converter</div>
      <div className="mt-3 space-y-2">
        <div>
          <input type="number" value={amount} onChange={(e) => setAmount(Number(e.target.value))} className="border rounded px-2 py-1" />
        </div>
        <div className="flex gap-2">
          <input value={base} onChange={(e) => setBase(e.target.value.toUpperCase())} className="border rounded px-2 py-1" />
          <input value={target} onChange={(e) => setTarget(e.target.value.toUpperCase())} className="border rounded px-2 py-1" />
        </div>
        <div>
          <Button onClick={async () => {
            try {
              const res = await realtimeAPI.convert(amount, base, target);
              setResult(res.converted);
            } catch (e) {
              console.error(e);
            }
          }}>Convert</Button>
        </div>
        {result !== null && <div className="text-sm">Result: {result}</div>}
      </div>
    </div>
  );
}

import { useCallback, useEffect, useRef, useState } from 'react';

const LOADING = { status: 'loading' };

/**
 * Loads one dashboard section when the page opens, and again when asked.
 *
 * section: { load, toLoaded, error }, a constant. load(cancelSignal, option) gives an ApiClient
 * result, toLoaded turns its data into the section's state, and error is the failure text.
 *
 * Only the latest request counts: a new one cancels the one before it, and an answer that
 * arrives late, good or bad, changes nothing. Leaving the page cancels the request.
 */
export default function useSection(section) {
  const [state, setState] = useState(LOADING);
  const latestRequest = useRef(null);

  const send = useCallback(
    async (option) => {
      latestRequest.current?.abort();
      const request = new AbortController();
      latestRequest.current = request;

      const result = await section.load(request.signal, option);
      if (latestRequest.current !== request || result.kind === 'cancelled') return;
      setState(
        result.kind === 'data'
          ? { status: 'loaded', ...section.toLoaded(result.data) }
          : { status: 'failed', error: section.error },
      );
    },
    [section],
  );

  useEffect(() => {
    send();
    return () => latestRequest.current.abort();
  }, [send]);

  const reload = (option) => {
    setState(LOADING);
    send(option);
  };

  return [state, reload];
}

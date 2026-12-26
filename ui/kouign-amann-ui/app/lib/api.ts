// Empty by default: the API is called on the same origin that served the UI.
// Set NEXT_PUBLIC_API_BASE_URL (e.g. http://localhost:8000) to target another server in dev.
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? '';

export const apiUrl = (path: string): string => `${API_BASE_URL}/api${path}`;

export interface HeapInfo {
  heap_id: string;
  description: string | null;
  start_date: string;
  end_date: string;
  picture_count: number;
  heap_year: number;
  heap_type: string;
}

export interface HeapDescription extends HeapInfo {
  picture_hashes: string[];
}

interface HeapPicturesResponse {
  heap_id: string;
  picture_hashes: string[];
}

const HEAP_TYPE_LABELS: Record<string, string> = {
  GROUPED: 'Groupé',
  NOT_GROUPED: 'Non groupé',
  OTHER: 'Autres',
};

const getJson = async <T>(path: string): Promise<T> => {
  const response = await fetch(apiUrl(path));

  if (!response.ok) {
    throw new Error(`Failed to fetch ${path}: ${response.statusText}`);
  }

  return response.json();
};

export const fetchHeaps = (): Promise<HeapDescription[]> => getJson('/heaps');

export const fetchHeapInfo = (heapId: string): Promise<HeapInfo> =>
  getJson(`/heap/${encodeURIComponent(heapId)}/info`);

export const fetchHeapPictureHashes = async (heapId: string): Promise<string[]> => {
  const data = await getJson<HeapPicturesResponse>(`/heap/${encodeURIComponent(heapId)}/pictures`);
  return data.picture_hashes;
};

export const pictureUrl = (hash: string): string =>
  apiUrl(`/picture/${encodeURIComponent(hash)}`);

export const thumbnailUrl = (hash: string, size = 400): string =>
  apiUrl(`/picture/${encodeURIComponent(hash)}/thumbnail?size=${size}`);

export const heapTypeLabel = (heapType: string): string =>
  HEAP_TYPE_LABELS[heapType] ?? heapType;

const formatDate = (isoDate: string): string =>
  new Date(isoDate).toLocaleDateString('fr-FR', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

export const formatPeriod = (startDate: string, endDate: string): string => {
  const start = formatDate(startDate);
  const end = formatDate(endDate);

  return start === end ? start : `Du ${start} au ${end}`;
};

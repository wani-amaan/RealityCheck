export function formatDate(isoString, fallback = 'Unknown date') {
  if (!isoString) return fallback;
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return fallback;
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function formatDateTime(isoString, fallback = 'Date unknown') {
  if (!isoString) return fallback;
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return fallback;
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function getSafeHttpUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') {
    return null;
  }
  try {
    const parsed = new URL(rawUrl.trim());
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.toString();
    }
    return null;
  } catch {
    return null;
  }
}

const SOURCE_TIER_LABELS = {
  primary_official: 'Primary official',
  recognised_institution: 'Recognised institution',
  peer_reviewed_academic: 'Peer-reviewed academic',
  authoritative_secondary: 'Authoritative source',
  low_confidence: 'Low-confidence web',
};

export function formatSourceTier(tier) {
  if (!tier || typeof tier !== 'string') return null;
  return SOURCE_TIER_LABELS[tier.trim()] || null;
}

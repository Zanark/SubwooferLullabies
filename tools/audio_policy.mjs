import policy from './audio_policy.json' with { type: 'json' };

export function validateReleaseDuration(seconds, title) {
  if (!Number.isFinite(seconds) || seconds < policy.min_duration_seconds
      || seconds > policy.max_duration_seconds) {
    throw new Error(`${title}: release duration must be ${policy.min_duration_seconds}-${policy.max_duration_seconds} seconds; got ${seconds}`);
  }
}

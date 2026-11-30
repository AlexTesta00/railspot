<script setup lang="ts">
/**
 * A range drawn as a bar that also spans zero, with a mark where zero lies (ADR-0022): a margin
 * from -6 to 13 minutes shows how much of it falls short. The text beside the bar states the same
 * range, so the bar is hidden from assistive technology.
 */
import { computed } from "vue";

const props = defineProps<{
  /** Lower end of the range, in any unit. */
  lower: number;
  /** Upper end of the range, in the same unit. */
  upper: number;
}>();

/** The range and zero as positions in percent of the bar, or null when there is nothing to draw. */
const bar = computed(() => {
  const low = Math.min(props.lower, 0);
  const span = Math.max(props.upper, 0) - low;
  if (span <= 0) {
    return null;
  }
  const at = (value: number) => ((value - low) / span) * 100;
  return {
    range: {
      left: `${at(props.lower).toFixed(1)}%`,
      right: `${(100 - at(props.upper)).toFixed(1)}%`,
    },
    zero: { left: `${at(0).toFixed(1)}%` },
  };
});
</script>

<template>
  <span v-if="bar !== null" class="range" aria-hidden="true">
    <span class="range__span" :style="bar.range"></span>
    <span class="range__zero" :style="bar.zero"></span>
  </span>
</template>

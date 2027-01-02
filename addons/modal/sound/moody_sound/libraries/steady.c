/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */
/* A time of day that stands still, preloaded into the process that hosts a plug-in (`host.py`).
 *
 * A synth seeds the free phases of its oscillators, its drift, and its noise from the time of day, so the same notes
 * come out different at every run. Here the time of day is a second chosen by MOODY_SOUND_SEED, and a minute later with
 * every minute that passes, so that code that waits for it is not stuck for good. The clock that measures how long
 * something takes is the kernel's own. */
#define _GNU_SOURCE
#include <stdlib.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#define EPOCH 1700000000L

/* The second every caller is told. */
static long now(void) {
  static long first, seed = -1;
  struct timespec passed;
  if (seed < 0) {
    const char *given = getenv("MOODY_SOUND_SEED");
    seed = given ? labs(atol(given)) % 1000000 : 0;
  }
  syscall(SYS_clock_gettime, CLOCK_MONOTONIC, &passed);
  if (!first) first = passed.tv_sec + 1;
  return EPOCH + seed + (passed.tv_sec + 1 - first) / 60 * 60;
}

int clock_gettime(clockid_t id, struct timespec *out) {
  if (id != CLOCK_REALTIME && id != CLOCK_REALTIME_COARSE) return (int)syscall(SYS_clock_gettime, id, out);
  out->tv_sec = now();
  out->tv_nsec = 0;
  return 0;
}

int gettimeofday(struct timeval *restrict out, void *restrict zone) {
  (void)zone;
  out->tv_sec = now();
  out->tv_usec = 0;
  return 0;
}

time_t time(time_t *out) {
  time_t at = now();
  if (out) *out = at;
  return at;
}

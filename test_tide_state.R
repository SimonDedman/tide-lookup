# Unit tests for .tide_state_from_series
# Synthetic semidiurnal sinusoid h(tau) = sin(2*pi*tau / T + phi)
# T = 12.42 * 3600 s (M2 period approximation)
# tau grid matches tide_predict defaults: +-6.5 h at 300 s steps

source("/home/simon/Dropbox/Galway/Analysis/R/tide-lookup/tide_predict.R")

T_semi <- 12.42 * 3600                              # period (s)
tau    <- seq(-6.5 * 3600, 6.5 * 3600, by = 300)   # 157-point grid

# Helper: build height vector for a given phase offset phi
make_h <- function(phi) sin(2 * pi * tau / T_semi + phi)

# ---- Test 1: event AT a maximum -> state "High" ----
# phi = pi/2 gives h = cos(2*pi*tau/T), which has its maximum at tau = 0.
h_high <- make_h(pi / 2)
r_high <- .tide_state_from_series(tau, h_high)
stopifnot(r_high$state == "High")
cat("PASS: High state (state =", r_high$state, ")\n")

# ---- Test 2: event AT a minimum -> state "Low" ----
# phi = -pi/2 gives h = -cos(2*pi*tau/T), minimum at tau = 0.
h_low <- make_h(-pi / 2)
r_low <- .tide_state_from_series(tau, h_low)
stopifnot(r_low$state == "Low")
cat("PASS: Low state (state =", r_low$state, ")\n")

# ---- Test 3: event on the rising limb -> state "Rising" ----
# phi = 0 gives h = sin(2*pi*tau/T), rising through 0 at tau = 0.
# Nearest extreme is T/4 = 3.095 h away, well beyond the 93.125-min threshold,
# so the function classifies by slope -> "Rising".
h_rising <- make_h(0)
r_rising <- .tide_state_from_series(tau, h_rising)
stopifnot(r_rising$state == "Rising")
cat("PASS: Rising state (state =", r_rising$state, ")\n")

# ---- Test 4: event on the falling limb -> state "Falling" ----
# phi = pi gives h = -sin(2*pi*tau/T), falling through 0 at tau = 0.
# Same logic as rising: nearest extreme is T/4 away -> "Falling".
h_falling <- make_h(pi)
r_falling <- .tide_state_from_series(tau, h_falling)
stopifnot(r_falling$state == "Falling")
cat("PASS: Falling state (state =", r_falling$state, ")\n")

# ---- Test 5: all-NA h vector -> state is NA ----
h_na <- rep(NA_real_, length(tau))
r_na <- .tide_state_from_series(tau, h_na)
stopifnot(is.na(r_na$state))
cat("PASS: all-NA h -> state is NA\n")

cat("ALL TESTS PASSED\n")

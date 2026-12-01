# Global tide-state prediction via FES2022/pyTMD (reticulate).
# Returns predicted tide height + a 4-level tidal state (Low/Rising/High/Falling)
# matching the Saving The Blue drumline analysis. See SETUP.md.
library(reticulate)

# Directory holding tide_fes.py: option > env var > the folder this file was source()d from.
.TIDE_PYDIR <- getOption("tide.pydir", Sys.getenv("TIDE_PYDIR", unset = local({
  f <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
  if (is.null(f)) getwd() else dirname(normalizePath(f))
})))

# Root data dir: holds fes2022b/ (downloaded grids) and region_cache/ (auto-built).
.tide_data_dir <- function() Sys.getenv("TIDE_DATA_DIR", unset = "~/tide-data")

.tide_state_from_series <- function(tau, h, half = 93.125 * 60) {
  # tau: seconds relative to event (0 = event), ascending; h: heights (m)
  if (all(is.na(h))) return(list(state = NA_character_, slope = NA_character_,
                                  rate = NA_real_, hrs = NA_real_, type = NA_character_))
  i0 <- which.min(abs(tau))                       # index nearest event (grid centre)
  n <- length(h); is_max <- is_min <- logical(n)
  if (n >= 3) {
  for (i in 2:(n - 1)) {
    if (isTRUE(h[i] >= h[i - 1] && h[i] >= h[i + 1])) is_max[i] <- TRUE
    if (isTRUE(h[i] <= h[i - 1] && h[i] <= h[i + 1])) is_min[i] <- TRUE
  }
  }
  ext <- which(is_max | is_min)
  if (!length(ext)) return(list(state = NA_character_, slope = NA_character_,
                                rate = NA_real_, hrs = NA_real_, type = NA_character_))
  j <- ext[which.min(abs(tau[ext] - tau[i0]))]    # nearest extreme to event
  type <- if (is_max[j]) "H" else "L"
  dt <- tau[j] - tau[i0]                           # +ve: extreme is in the future
  hrs <- dt / 3600
  # central difference at the event: signed rate of change of water level (m/hr).
  # |rate| is the water-movement magnitude (near 0 at slack, max mid-cycle); its sign
  # gives the flood/ebb direction that `slope` reports categorically.
  ihi <- min(i0 + 1, n); ilo <- max(i0 - 1, 1)
  rate <- if (ihi == ilo) NA_real_ else
    (h[ihi] - h[ilo]) / ((tau[ihi] - tau[ilo]) / 3600)
  slope <- if (h[ihi] - h[ilo] >= 0) "rising" else "falling"
  state <- if (abs(dt) <= half) (if (type == "H") "High" else "Low")
           else if (slope == "rising") "Rising" else "Falling"
  list(state = state, slope = slope, rate = rate, hrs = hrs, type = type)
}

tide_predict <- function(data,
                         lat = "lat", lon = "lon", datetime = "datetime",
                         model_dir = getOption("tide.model_dir",
                           file.path(.tide_data_dir(), "fes2022b", "ocean_tide_extrapolated")),
                         cache_dir = getOption("tide.cache_dir",
                           file.path(.tide_data_dir(), "region_cache")),
                         venv = getOption("tide.venv", "~/.venvs/tide"),
                         window_h = 6.5, step_s = 300) {
  stopifnot(inherits(data[[datetime]], "POSIXct"))
  model_dir <- path.expand(model_dir); cache_dir <- path.expand(cache_dir)
  if (!dir.exists(model_dir))
    stop("FES2022 grids not found at '", model_dir, "'. Set TIDE_DATA_DIR or ",
         "options(tide.model_dir=); see SETUP.md.")
  use_virtualenv(venv, required = TRUE)
  tf <- import_from_path("tide_fes", path = .TIDE_PYDIR)

  ev <- as.numeric(data[[datetime]])               # UTC unix seconds (tz-independent)
  la <- as.numeric(data[[lat]]); lo <- as.numeric(data[[lon]])
  tau <- seq(-window_h * 3600, window_h * 3600, by = step_s)
  g <- length(tau); n <- nrow(data)

  lon_v <- rep(lo, each = g); lat_v <- rep(la, each = g)
  t_v   <- rep(ev, each = g) + rep(tau, times = n)
  z <- tf$predict_heights(lon_v, lat_v, t_v, model_dir, cache_dir)
  H <- matrix(as.numeric(z), nrow = g, ncol = n)

  res <- lapply(seq_len(n), function(k) .tide_state_from_series(tau, H[, k]))
  i0 <- which.min(abs(tau))
  data$tide_height_m         <- H[i0, ]
  data$tide_slope            <- vapply(res, `[[`, "", "slope")
  data$tide_rate_m_per_hr    <- vapply(res, `[[`, 0, "rate")
  data$hours_to_nearest_extreme <- vapply(res, `[[`, 0, "hrs")
  data$nearest_extreme_type  <- vapply(res, `[[`, "", "type")
  data$tidal_state <- factor(vapply(res, `[[`, "", "state"),
                             levels = c("Low", "Rising", "High", "Falling"))
  nbad <- sum(is.na(data$tidal_state))
  if (nbad) warning(sprintf("%d of %d points returned no tide (land/masked)", nbad, n))
  data
}

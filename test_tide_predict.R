source("/home/simon/Dropbox/Galway/Analysis/R/tide-lookup/tide_predict.R")
d <- data.frame(lat = 24.42976, lon = -77.70591,
                datetime = as.POSIXct("2023-03-20 12:00:00", tz = "America/New_York"))
out <- tide_predict(d)
stopifnot(is.finite(out$tide_height_m[1]))
stopifnot(as.character(out$tidal_state[1]) %in% c("Low", "Rising", "High", "Falling"))
stopifnot(out$tide_slope[1] %in% c("rising", "falling"))
cat("PASS: state=", as.character(out$tidal_state[1]),
    " height=", round(out$tide_height_m[1], 3), "m  slope=", out$tide_slope[1], "\n")

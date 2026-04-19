# =====================================================
# analysis.R (UPDATED: WITH MONTE CARLO FOR TBF NORMALIZATION)
# =====================================================
# Monte Carlo digunakan untuk mengkonversi TBF dari jam kalender
# ke running hours menggunakan data Excel RunningHours.xlsx

# 1. INPUT HANDLING
args <- commandArgs(trailingOnly = TRUE)
if (length(args) == 0) stop("Error: Tidak ada file input.")
input_file <- args[1]

# Optional: Running Hours Excel (default: RunningHours.xlsx)
running_hours_file <- if(length(args) >= 2) args[2] else "RunningHours.xlsx"

# 2. LIBRARIES
suppressPackageStartupMessages({
  if(!require(fitdistrplus)) stop("Library 'fitdistrplus' belum terinstall.")
  if(!require(goftest)) stop("Library 'goftest' belum terinstall.")
  if(!require(readxl)) stop("Library 'readxl' belum terinstall.")
})

# 3. LOAD RUNNING HOURS DATA (FOR MONTE CARLO)
running_hours_data <- NULL
daily_hours_pool <- NULL

tryCatch({
  if (file.exists(running_hours_file)) {
    rh_df <- read_excel(running_hours_file)

    # Normalize column names
    colnames(rh_df) <- trimws(colnames(rh_df))

    # Map column names (handle newline characters)
    col_map <- c(
      "Mesin Urea IB\nA" = "Line_A",
      "Mesin Urea IB\nB" = "Line_B",
      "Mesin Urea IB\nC" = "Line_C",
      "Mesin Urea IB\nD" = "Line_D"
    )

    for (old_name in names(col_map)) {
      if (old_name %in% colnames(rh_df)) {
        colnames(rh_df)[colnames(rh_df) == old_name] <- col_map[old_name]
      }
    }

    # Convert date column
    if ("Tanggal" %in% colnames(rh_df)) {
      rh_df$Tanggal <- as.Date(rh_df$Tanggal)
    }

    # Aggregate by date (sum all shifts)
    line_cols <- c("Line_A", "Line_B", "Line_C", "Line_D")
    available_cols <- line_cols[line_cols %in% colnames(rh_df)]

    if (length(available_cols) > 0 && "Tanggal" %in% colnames(rh_df)) {
      # Create daily totals
      running_hours_data <- aggregate(
        rh_df[, available_cols, drop=FALSE],
        by = list(Date = rh_df$Tanggal),
        FUN = sum, na.rm = TRUE
      )

      # Create pool of daily hours for Monte Carlo sampling (all lines combined)
      all_daily_hours <- c()
      for (col in available_cols) {
        all_daily_hours <- c(all_daily_hours, running_hours_data[[col]])
      }
      daily_hours_pool <- all_daily_hours[!is.na(all_daily_hours) & all_daily_hours > 0]

      cat(paste("DEBUG: Loaded", nrow(running_hours_data), "days of running hours data\n"))
      cat(paste("DEBUG: Daily hours pool size:", length(daily_hours_pool), "\n"))
      cat(paste("DEBUG: Avg daily hours:", round(mean(daily_hours_pool), 2), "\n"))
    }
  }
}, error = function(e) {
  cat(paste("Warning: Could not load running hours data:", e$message, "\n"))
})

# =====================================================
# MONTE CARLO FUNCTION: Estimate Running Hours for Period
# =====================================================
estimate_running_hours_mc <- function(start_date, end_date, running_data, daily_pool, n_sim = 500) {
  # If we have actual data for this period, use it
  if (!is.null(running_data) && "Date" %in% colnames(running_data)) {
    # Filter data within date range
    mask <- running_data$Date >= start_date & running_data$Date <= end_date
    period_data <- running_data[mask, ]

    if (nrow(period_data) > 0) {
      # Sum all available line columns
      line_cols <- c("Line_A", "Line_B", "Line_C", "Line_D")
      available <- line_cols[line_cols %in% colnames(period_data)]

      if (length(available) > 0) {
        # Return mean across lines (or could be specific line)
        total_per_day <- rowSums(period_data[, available, drop=FALSE], na.rm=TRUE) / length(available)
        actual_hours <- sum(total_per_day, na.rm=TRUE)

        if (actual_hours > 0) {
          return(actual_hours)
        }
      }
    }
  }

  # If no actual data, use Monte Carlo simulation
  if (!is.null(daily_pool) && length(daily_pool) > 0) {
    days_in_period <- as.numeric(difftime(end_date, start_date, units = "days"))
    if (days_in_period <= 0) days_in_period <- 1

    simulated_totals <- numeric(n_sim)
    for (i in 1:n_sim) {
      # Sample random daily hours for each day in period
      sampled_days <- sample(daily_pool, size = ceiling(days_in_period), replace = TRUE)
      simulated_totals[i] <- sum(sampled_days)
    }

    return(median(simulated_totals))
  }

  # Fallback: Use calendar hours (original behavior)
  return(as.numeric(difftime(end_date, start_date, units = "hours")))
}

# 4. DATA PROCESSING
tryCatch({
  data <- read_excel(input_file)
  colnames(data) <- toupper(colnames(data))
  colnames(data) <- trimws(colnames(data))

  # Mapping Columns
  if ("TGL. MULAI" %in% colnames(data)) {
    data$start_time <- as.POSIXct(data$`TGL. MULAI`, format="%d-%m-%Y %H:%M")
  } else if ("START_TIME" %in% colnames(data)) {
    data$start_time <- as.POSIXct(data$START_TIME)
  } else {
    stop("Kolom 'TGL. MULAI' atau 'start_time' tidak ditemukan.")
  }

  if ("TGL. SELESAI" %in% colnames(data)) {
    data$end_time <- as.POSIXct(data$`TGL. SELESAI`, format="%d-%m-%Y %H:%M")
  } else if ("END_TIME" %in% colnames(data)) {
    data$end_time <- as.POSIXct(data$END_TIME)
  } else {
    data$end_time <- NA
  }

  data <- data[!is.na(data$start_time),]
  data <- data[order(data$start_time), ]

  # Calculate MTTR (Mean Time To Repair) - tetap pakai jam kalender
  if (!all(is.na(data$end_time))) {
    repair_times <- as.numeric(difftime(data$end_time, data$start_time, units="hours"))
    repair_times <- repair_times[is.finite(repair_times) & repair_times > 0]
    mttr <- mean(repair_times, na.rm=TRUE)
  } else {
    mttr <- 0
  }

  # =====================================================
  # MONTE CARLO TBF CALCULATION (Running Hours Based)
  # =====================================================
  # Instead of calendar hours, we estimate actual running hours
  # between each failure using Excel data + Monte Carlo

  n_failures <- nrow(data)
  tbf <- numeric(0)

  if (n_failures >= 2) {
    for (i in 2:n_failures) {
      start_dt <- as.Date(data$start_time[i-1])
      end_dt <- as.Date(data$start_time[i])

      # Use Monte Carlo to estimate running hours in this period
      running_hours <- estimate_running_hours_mc(
        start_dt, end_dt,
        running_hours_data,
        daily_hours_pool
      )

      if (is.finite(running_hours) && running_hours > 0.01) {
        tbf <- c(tbf, running_hours)
      }
    }
  }

  # Fallback to calendar if MC produces no valid TBF
  if (length(tbf) < 5) {
    cat("DEBUG: Monte Carlo TBF insufficient, falling back to calendar hours\n")
    tbf <- as.numeric(diff(data$start_time), units="hours")
    tbf <- tbf[is.finite(tbf) & tbf > 0.01]
  }

  if(length(tbf) < 5) stop("Data TBF valid terlalu sedikit (< 5).")

  cat(paste("DEBUG: Final TBF count:", length(tbf), "\n"))
  cat(paste("DEBUG: TBF range:", round(min(tbf),2), "-", round(max(tbf),2), "hours\n"))

# Calculate Current Status (Hours since last repair/failure)
last_failure_date <- max(data$start_time, na.rm=TRUE)
# Prefer repair completion time for reference if available.
if ("end_time" %in% colnames(data)) {
  last_idx <- which.max(data$start_time)
  if (length(last_idx) == 1 && !is.na(data$end_time[last_idx])) {
    last_failure_date <- data$end_time[last_idx]
  }
}
current_time <- Sys.time()

  # Use Monte Carlo for current running hours too
  hours_since_last_failure <- estimate_running_hours_mc(
    as.Date(last_failure_date),
    as.Date(current_time),
    running_hours_data,
    daily_hours_pool
  )
  if (hours_since_last_failure < 0) hours_since_last_failure <- 0

  # Split Data (80% Train, 20% Test) for Accuracy Metrics
  n_total <- length(tbf)
  n_train <- floor(0.8 * n_total)
  train_data <- tbf[1:n_train]
  test_data <- tbf[(n_train + 1):n_total]

  if(length(test_data) < 1) {
      train_data <- tbf
      test_data <- tbf
  }

}, error = function(e) stop(paste("Data Processing Error:", e$message)))

# 5. FITTING DISTRIBUSI (ON TRAIN DATA)
fit.norm <- tryCatch(fitdist(train_data, "norm"), error=function(e) NULL)
fit.ln   <- tryCatch(fitdist(train_data, "lnorm"), error=function(e) NULL)
fit.weib <- tryCatch(fitdist(train_data, "weibull"), error=function(e) NULL)
fit.exp  <- tryCatch(fitdist(train_data, "exp"), error=function(e) NULL)

models <- list(Normal=fit.norm, Lognormal=fit.ln, Weibull=fit.weib, Exponential=fit.exp)
models <- models[!sapply(models, is.null)]

if(length(models) == 0) stop("Gagal melakukan fitting ke semua distribusi.")

# 6. SELEKSI MODEL (AD & P-VALUE)
tryCatch({
  results_table <- data.frame(Dist=character(), AD=numeric(), PValue=numeric(), stringsAsFactors=FALSE)

  for(name in names(models)) {
    m <- models[[name]]
    est <- m$estimate

    ad_stat <- NA
    p_val <- NA

    tryCatch({
      if(name == "Normal") {
        test <- ad.test(train_data, "pnorm", mean=est["mean"], sd=est["sd"])
      } else if(name == "Lognormal") {
        test <- ad.test(train_data, "plnorm", meanlog=est["meanlog"], sdlog=est["sdlog"])
      } else if(name == "Weibull") {
        test <- ad.test(train_data, "pweibull", shape=est["shape"], scale=est["scale"])
      } else if(name == "Exponential") {
        test <- ad.test(train_data, "pexp", rate=est["rate"])
      }

      ad_stat <- as.numeric(test$statistic)
      p_val <- as.numeric(test$p.value)
    }, error=function(e) {
      g <- gofstat(m)
      ad_stat <<- g$ad
      p_val <<- NA
    })

    results_table[nrow(results_table) + 1, ] <- list(name, ad_stat, p_val)
  }

  results_table$PValueSafe <- results_table$PValue
  results_table$PValueSafe[is.na(results_table$PValueSafe)] <- 0
  results_table$Pass <- results_table$PValueSafe > 0.05

  results_table <- results_table[order(-as.numeric(results_table$Pass), results_table$AD), ]

  best_name <- results_table$Dist[1]
  best_fit <- models[[best_name]]

  cat(paste("DEBUG_SELECTION: Selected", best_name, "AD=", results_table$AD[1], "P-Val=", results_table$PValue[1], "Pass=", results_table$Pass[1], "\n"))

}, error = function(e) stop(paste("Model Selection Error:", e$message)))

# 7. HITUNG MTBF & MTTF
est <- as.list(best_fit$estimate)
mtbf <- 0

if (best_fit$distname == "weibull") {
  mtbf <- est$scale * gamma(1 + (1/est$shape))
} else if (best_fit$distname == "exp") {
  mtbf <- 1 / est$rate
} else if (best_fit$distname == "lnorm") {
  mtbf <- exp(est$meanlog + (est$sdlog^2 / 2))
} else if (best_fit$distname == "norm") {
  mtbf <- est$mean
}

mttf <- mtbf - mttr
if (mttf < 0) mttf <- 0

# 8. HITUNG TITIK KRITIS (CRITICAL TIME @ Reliability 30%)
critical_time <- 0
prob_fail <- 0.70

if (best_fit$distname == "weibull") {
  critical_time <- qweibull(prob_fail, est$shape, est$scale)
} else if (best_fit$distname == "exp") {
  critical_time <- qexp(prob_fail, est$rate)
} else if (best_fit$distname == "lnorm") {
  critical_time <- qlnorm(prob_fail, est$meanlog, est$sdlog)
} else if (best_fit$distname == "norm") {
  critical_time <- qnorm(prob_fail, est$mean, est$sd)
}

# 9. HITUNG ACCURACY METRICS (ON TEST DATA 20%)
predicted_val <- mtbf
actual_vals <- test_data

agg_mape <- sum(abs(predicted_val - actual_vals)) / sum(actual_vals) * 100

q_low <- 0
q_high <- 0

if (best_fit$distname == "weibull") {
  q_low <- qweibull(0.025, est$shape, est$scale)
  q_high <- qweibull(0.975, est$shape, est$scale)
} else if (best_fit$distname == "exp") {
  q_low <- qexp(0.025, est$rate)
  q_high <- qexp(0.975, est$rate)
} else if (best_fit$distname == "lnorm") {
  q_low <- qlnorm(0.025, est$meanlog, est$sdlog)
  q_high <- qlnorm(0.975, est$meanlog, est$sdlog)
} else if (best_fit$distname == "norm") {
  q_low <- qnorm(0.025, est$mean, est$sd)
  q_high <- qnorm(0.975, est$mean, est$sd)
}

covered_count <- sum(actual_vals >= q_low & actual_vals <= q_high)
coverage_prob <- (covered_count / length(actual_vals)) * 100

rmse <- sqrt(mean((predicted_val - actual_vals)^2))
mean_rel_error <- mean(abs(predicted_val - actual_vals) / actual_vals)

# 10. OUTPUT DATA
cat("\n=== DATA_RESULT_START ===\n")
cat(paste("DISTRIBUTION|", best_name, "\n", sep=""))
cat(paste("MTBF|", mtbf, "\n", sep=""))
cat(paste("MTTR|", mttr, "\n", sep=""))
cat(paste("MTTF|", mttf, "\n", sep=""))
cat(paste("CRITICAL_TIME_30|", critical_time, "\n", sep=""))
cat(paste("AGG_MAPE|", agg_mape, "\n", sep=""))
cat(paste("COVERAGE_PROB|", coverage_prob, "\n", sep=""))
cat(paste("RMSE|", rmse, "\n", sep=""))
cat(paste("MEAN_REL_ERROR|", mean_rel_error, "\n", sep=""))

if (best_fit$distname == "weibull") {
  cat(paste("WEIBULL_BETA|", est$shape, "\n", sep=""))
  cat(paste("WEIBULL_ETA|", est$scale, "\n", sep=""))
} else if (best_fit$distname == "norm") {
  cat(paste("NORMAL_MEAN|", est$mean, "\n", sep=""))
  cat(paste("NORMAL_SD|", est$sd, "\n", sep=""))
} else if (best_fit$distname == "lnorm") {
  cat(paste("LOGNORMAL_MEANLOG|", est$meanlog, "\n", sep=""))
  cat(paste("LOGNORMAL_SDLOG|", est$sdlog, "\n", sep=""))
} else if (best_fit$distname == "exp") {
  cat(paste("EXPONENTIAL_RATE|", est$rate, "\n", sep=""))
}

# Current Status - now based on Monte Carlo estimated running hours
curr_t <- hours_since_last_failure
curr_rel <- 0
if (best_fit$distname == "weibull") {
    curr_rel <- exp(-((curr_t/est$scale)^est$shape))
} else if (best_fit$distname == "exp") {
    curr_rel <- exp(-est$rate * curr_t)
} else if (best_fit$distname == "lnorm") {
    curr_rel <- 1 - plnorm(curr_t, est$meanlog, est$sdlog)
} else if (best_fit$distname == "norm") {
    curr_rel <- 1 - pnorm(curr_t, est$mean, est$sd)
}
cat(paste("CURRENT_RUNNING_HOURS|", curr_t, "\n", sep=""))
cat(paste("CURRENT_RELIABILITY|", curr_rel, "\n", sep=""))

# Output last failure date (for maintenance schedule calculation)
cat(paste("LAST_FAILURE_DATE|", format(last_failure_date, "%Y-%m-%d %H:%M:%S"), "\n", sep=""))

cat("=== DATA_RESULT_END ===\n")

# AD Table Output
cat("\n=== AD_TABLE_START ===\n")
for(i in 1:nrow(results_table)) {
   d_name <- results_table$Dist[i]
   d_ad <- results_table$AD[i]
   d_p <- results_table$PValueSafe[i]
   cat(paste(d_name, "|", d_ad, "|", d_p, "\n", sep=""))
}
cat("=== AD_TABLE_END ===\n")

# MLE Parameters Table Output (all fitted distributions)
cat("\n=== MLE_TABLE_START ===\n")
for(name in names(models)) {
  m <- models[[name]]
  est <- m$estimate

  if(name == "Normal") {
    cat(paste(name, "|", est["mean"], "|", est["sd"], "|", "NA", "|", "NA", "\n", sep=""))
  } else if(name == "Lognormal") {
    cat(paste(name, "|", est["meanlog"], "|", est["sdlog"], "|", "NA", "|", "NA", "\n", sep=""))
  } else if(name == "Weibull") {
    cat(paste(name, "|", est["shape"], "|", est["scale"], "|", "NA", "|", "NA", "\n", sep=""))
  } else if(name == "Exponential") {
    cat(paste(name, "|", est["rate"], "|", "NA", "|", "NA", "|", "NA", "\n", sep=""))
  }
}
cat("=== MLE_TABLE_END ===\n")

# 11. GENERATE PLOTS
if (dir.exists("plots")) unlink("plots", recursive = TRUE)
dir.create("plots")

x_seq <- seq(0, max(tbf)*1.2, length.out=1000)
t_vals <- x_seq
colors <- c("blue", "red", "darkgreen", "purple")

show_plot_error <- function(msg) {
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1))
  text(0.5, 0.5, msg, cex = 1.2)
}

# --- PLOT 1: PDF ---
png("plots/PDF.png", width=900, height=600)
tryCatch({
  h <- hist(tbf, plot=FALSE)
  max_y <- max(h$density) * 1.5

  hist(tbf, freq=FALSE, col="#f0f2f6", border="white",
       main=paste("PDF Plot (Best:", best_name, ") - Running Hours Based"),
       xlab="Running Hours", ylab="Density",
       ylim=c(0, max_y), xlim=c(0, max(tbf) * 1.1), las=1)

  lines(density(tbf), col="gray50", lwd=2, lty=2)

  for(i in 1:length(models)) {
    m <- models[[i]]
    y <- rep(0, length(x_seq))
    if(m$distname == "norm") y <- dnorm(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "lnorm") y <- dlnorm(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "weibull") y <- dweibull(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "exp") y <- dexp(x_seq, m$estimate[1])
    lines(x_seq, y, col=colors[i], lwd=(if(names(models)[i]==best_name) 3 else 1))
  }

  legend("topright", legend=c("Data", names(models)),
         col=c("gray50", colors[1:length(models)]),
         lty=1, lwd=2, bty="n")
}, error=function(e) show_plot_error(paste("Plot Error:", e$message)))
invisible(dev.off())

# --- PLOT 2: CDF ---
png("plots/CDF.png", width=900, height=600)
tryCatch({
  plot(ecdf(tbf), col="black", lwd=3, main="CDF Plot", xlab="Running Hours", ylab="Probability")

  for(i in 1:length(models)) {
    m <- models[[i]]
    y <- rep(0, length(x_seq))
    if(m$distname == "norm") y <- pnorm(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "lnorm") y <- plnorm(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "weibull") y <- pweibull(x_seq, m$estimate[1], m$estimate[2])
    if(m$distname == "exp") y <- pexp(x_seq, m$estimate[1])
    lines(x_seq, y, col=colors[i], lwd=(if(names(models)[i]==best_name) 3 else 1))
  }
  legend("bottomright", legend=names(models), col=colors[1:length(models)], lwd=2, bty="n")
}, error=function(e) show_plot_error("Plot Error"))
invisible(dev.off())

# --- PLOT 3: RELIABILITY ---
png("plots/Reliability.png", width=800, height=600)
tryCatch({
  R_t <- rep(0, length(t_vals))

  if (best_fit$distname == "weibull") R_t <- 1 - pweibull(t_vals, est$shape, est$scale)
  if (best_fit$distname == "exp") R_t <- 1 - pexp(t_vals, est$rate)
  if (best_fit$distname == "lnorm") R_t <- 1 - plnorm(t_vals, est$meanlog, est$sdlog)
  if (best_fit$distname == "norm") R_t <- 1 - pnorm(t_vals, est$mean, est$sd)

  plot(t_vals, R_t, type="l", col="darkgreen", lwd=3,
       main=paste("Reliability Function -", best_name),
       xlab="Running Hours", ylab="Reliability R(t)", ylim=c(0,1))
  grid()
}, error=function(e) show_plot_error("Calc Error"))
invisible(dev.off())

# --- PLOT 4: HAZARD RATE ---
png("plots/Hazard.png", width=800, height=600)
tryCatch({
  h_t <- rep(0, length(t_vals))

  if (best_fit$distname == "weibull") h_t <- dweibull(t_vals, est$shape, est$scale) / (1 - pweibull(t_vals, est$shape, est$scale))
  if (best_fit$distname == "exp") h_t <- rep(est$rate, length(t_vals))
  if (best_fit$distname == "lnorm") h_t <- dlnorm(t_vals, est$meanlog, est$sdlog) / (1 - plnorm(t_vals, est$meanlog, est$sdlog))
  if (best_fit$distname == "norm") h_t <- dnorm(t_vals, est$mean, est$sd) / (1 - pnorm(t_vals, est$mean, est$sd))

  h_t[!is.finite(h_t)] <- 0

  plot(t_vals, h_t, type="l", col="darkred", lwd=3,
       main=paste("Hazard Rate -", best_name),
       xlab="Running Hours", ylab="Hazard h(t)")
  grid()
}, error=function(e) show_plot_error("Calc Error"))
invisible(dev.off())

# --- PLOT 5: QQ PLOT ---
png("plots/QQ.png", width=800, height=600)
tryCatch({
  qqcomp(best_fit, main = paste("Q-Q Plot -", best_name))
}, error = function(e) {
  show_plot_error(paste("QQ Plot Gagal:", e$message))
})
invisible(dev.off())

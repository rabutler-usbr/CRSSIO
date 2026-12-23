
# get the elevation volume tables, and save them as system data

message("Do you need to update the end year of sacramento yt data?")

res <- c("blueMesa", "flamingGorge", "mead", "navajo", "powell") # reservoirs

getData <- function(res) 
{
  tmp <- read.csv(file.path("data-raw", paste0(res, "ElevationVolume.csv")))
  tmp
}

evTables <- lapply(res, getData)
names(evTables) <- tolower(res)

py_data_dir <- file.path("python", "src", "crssio", "data")
py_ev_dir <- file.path(py_data_dir, "elevation_volume")
py_sac_dir <- file.path(py_data_dir, "sacramento")
dir.create(py_ev_dir, recursive = TRUE, showWarnings = FALSE)
dir.create(py_sac_dir, recursive = TRUE, showWarnings = FALSE)

for (r in names(evTables)) {
  out <- data.frame(
    Elevation = evTables[[r]][, 1],
    Storage = evTables[[r]][, 2]
  )
  write.csv(
    out,
    file.path(py_ev_dir, paste0(r, ".csv")),
    row.names = FALSE
  )
}

# and get the latest sacramento year type data 
sacYT <- CRSSIO::sac_year_type_get()

sac_yt <- data.frame(
  period = format(
    as.POSIXct(
      as.numeric(zoo::index(sacYT)),
      origin = "1970-01-01",
      tz = "UTC"
    ),
    "%Y-%m"
  ),
  YrTypeNum = as.numeric(zoo::coredata(sacYT)[, 1])
)
write.csv(
  sac_yt,
  file.path("data-raw", "sacramentoYearType.csv"),
  row.names = FALSE
)
write.csv(
  sac_yt,
  file.path(py_sac_dir, "year_type.csv"),
  row.names = FALSE
)
  
# sacramento 4 gage paleo data ----------------
sac_paleo <- read.table("data-raw/sacramentofourupdate.txt", skip = 3, nrows = 1006)
sac_paleo2 <- read.table("data-raw/sacramentofourupdate.txt", skip = 1009)

sac_paleo <- rbind(sac_paleo, sac_paleo2[, 1:2])
sac_paleo$V1 <- zoo::as.yearmon(paste("Dec", sac_paleo$V1))

sac_paleo_wy_vol <- xts::xts(sac_paleo$V2, sac_paleo$V1)
colnames(sac_paleo_wy_vol) <- "WY_vol"

sac_paleo_data <- data.frame(
  period = format(
    as.POSIXct(
      as.numeric(zoo::index(sac_paleo_wy_vol)),
      origin = "1970-01-01",
      tz = "UTC"
    ),
    "%Y-%m"
  ),
  WY_vol = as.numeric(zoo::coredata(sac_paleo_wy_vol)[, 1])
)
write.csv(
  sac_paleo_data,
  file.path(py_sac_dir, "paleo_wy_volume.csv"),
  row.names = FALSE
)

usethis::use_data(evTables, sacYT, sac_paleo_wy_vol, 
                  internal = TRUE, overwrite = TRUE)

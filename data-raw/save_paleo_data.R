zz <- read.csv('data-raw/woodhouse_leesB.csv')
colnames(zz) <- c('year', 'LeesFerry')
zz$month <- 'September'

woodhouse <- as_nfd(zz, flow_space = 'total', time_step = 'annual', year = 'wy')

usethis::use_data(woodhouse)

py_paleo_dir <- file.path("python", "src", "crssio", "data", "paleo")
dir.create(py_paleo_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(
  data.frame(
    period = sprintf("%04d-09", zz$year),
    LeesFerry = zz$LeesFerry
  ),
  file.path(py_paleo_dir, "woodhouse.csv"),
  row.names = FALSE
)

zz <- read.csv('data-raw/meko2017.csv')
colnames(zz) <- c('year', 'LeesFerry')
zz$month <- 'September'

meko2017 <- as_nfd(zz, flow_space = 'total', time_step = 'annual', year = 'wy')

usethis::use_data(meko2017)

write.csv(
  data.frame(
    period = sprintf("%04d-09", zz$year),
    LeesFerry = zz$LeesFerry
  ),
  file.path(py_paleo_dir, "meko2017.csv"),
  row.names = FALSE
)

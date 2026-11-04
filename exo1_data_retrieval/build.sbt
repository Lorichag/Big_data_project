    ThisBuild / version := "0.1.0-SNAPSHOT"

ThisBuild / scalaVersion := "2.13.18"

lazy val root = (project in file("."))
    .settings(
        name := "ex01_data_retrieval",
        libraryDependencies +=
            "software.amazon.awssdk" % "s3" % "2.31.54"
    )

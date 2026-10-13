import java.net.URI
import java.net.http.{HttpClient, HttpRequest, HttpResponse}
import java.time.Duration

import software.amazon.awssdk.auth.credentials.{
  AwsBasicCredentials,
  StaticCredentialsProvider
}
import software.amazon.awssdk.regions.Region
import software.amazon.awssdk.services.s3.S3Client
import software.amazon.awssdk.services.s3.model.{
  PutObjectRequest,
  HeadBucketRequest,
  CreateBucketRequest,
  S3Exception
}
import software.amazon.awssdk.core.sync.RequestBody
import software.amazon.awssdk.services.s3.S3Configuration

import scala.jdk.CollectionConverters._

object Main {

  private val bucket = "nyc-raw"

  private val endpoint = "http://localhost:9000"

  private val months = Seq(
    "2025-09",
    "2025-10",
    "2025-11"
  )

  def main(args: Array[String]): Unit = {

    val credentials = AwsBasicCredentials.create(
      "rustfsadmin",
      "rustfsadmin"
    )

    val s3 = S3Client.builder()
      .endpointOverride(URI.create(endpoint))
      .region(Region.US_EAST_1)
      .credentialsProvider(
        StaticCredentialsProvider.create(credentials)
      )
      .serviceConfiguration(
        S3Configuration.builder()
          .pathStyleAccessEnabled(true)
          .build()
      )
      .build()

    val http = HttpClient.newBuilder()
      .connectTimeout(Duration.ofSeconds(30))
      .followRedirects(HttpClient.Redirect.NORMAL)
      .build()

    try {
      // Vérifier que le bucket existe
      s3.headBucket(
        HeadBucketRequest.builder()
          .bucket(bucket)
          .build()
      )

      months.foreach { month =>
        val fileName = s"yellow_tripdata_${month}.parquet"
        val url =
          s"https://d37ci6vzurychx.cloudfront.net/trip-data/$fileName"

        println(s"Téléchargement et transfert : $fileName")

        val request = HttpRequest.newBuilder()
          .uri(URI.create(url))
          .timeout(Duration.ofMinutes(10))
          .GET()
          .build()

        val response = http.send(
          request,
          HttpResponse.BodyHandlers.ofInputStream()
        )

        try {
          if (response.statusCode() != 200) {
            throw new RuntimeException(
              s"Erreur HTTP ${response.statusCode()} pour $url"
            )
          }

          val contentLength = response.headers()
            .firstValueAsLong("Content-Length")

          if (contentLength.isEmpty) {
            throw new RuntimeException(
              s"Taille du fichier inconnue pour $fileName"
            )
          }

          val putRequest = PutObjectRequest.builder()
            .bucket(bucket)
            .key(fileName)
            .contentType("application/vnd.apache.parquet")
            .build()

          s3.putObject(
            putRequest,
            RequestBody.fromInputStream(
              response.body(),
              contentLength.getAsLong
            )
          )

          println(s"Transfert réussi : $fileName")

        } finally {
          response.body().close()
        }
      }

      println("Collecte terminée !")

    } finally {
      s3.close()
    }
  }
}
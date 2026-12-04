plugins {
    id("com.android.dynamic-feature")
    id("org.jetbrains.kotlin.plugin.compose")
}

val installTimeModules = providers.gradleProperty("installTimeModules").orElse("").get()
    .split(',').map(String::trim)

android {
    namespace = "vn.nhom9.baotri.diagnosis"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        minSdk = 26
    }

    if ("diagnosis" in installTimeModules) {
        sourceSets.getByName("main").manifest.srcFile("src/installTime/AndroidManifest.xml")
    }

    buildFeatures {
        compose = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":app"))
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.compose.foundation:foundation:1.9.0")
    implementation("androidx.compose.material3:material3:1.3.2")
    implementation("com.google.android.play:feature-delivery:2.1.0")
}

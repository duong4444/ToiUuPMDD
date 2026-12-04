plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.google.devtools.ksp")
}

val studyVariant = providers.gradleProperty("studyVariant").orElse("D").get()
require(studyVariant in setOf("A", "B", "C", "D")) { "studyVariant must be A, B, C or D" }
val moduleNames = setOf("manual", "diagnosis", "report")
val installTimeModules = providers.gradleProperty("installTimeModules").orElse("").get()
    .split(',').map(String::trim).filter(String::isNotEmpty)
require(installTimeModules.all { it in moduleNames }) { "Unknown module in installTimeModules" }

android {
    namespace = "vn.nhom9.baotri"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        applicationId = "vn.nhom9.baotri"
        minSdk = 26
        targetSdk = 37
        versionCode = 2
        versionName = "0.2.0"
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("debug")
            isMinifyEnabled = studyVariant != "A"
            isShrinkResources = studyVariant in setOf("C", "D")
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                if (studyVariant == "D") "keep-catalog-narrow.pro" else "keep-catalog-wide.pro",
            )
        }
    }

    buildFeatures {
        compose = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    dynamicFeatures += moduleNames.map { ":$it" }.toSet()
}

ksp {
    arg("room.schemaLocation", "${projectDir}/schemas")
}

dependencies {
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.fragment:fragment:1.8.9")
    implementation("androidx.compose.foundation:foundation:1.9.0")
    implementation("androidx.compose.material3:material3:1.3.2")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.4")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.9.4")
    implementation("androidx.room:room-runtime:2.8.4")
    ksp("androidx.room:room-compiler:2.8.4")
    implementation("com.google.android.play:feature-delivery:2.1.0")
}

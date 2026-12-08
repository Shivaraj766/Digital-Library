import 'package:flutter/material.dart';

const cyan = Color(0xff22d3ee);
const paleCyan = Color(0xffa5f3fc);
const navy = Color(0xff111827);
const muted = Color(0xffd1d5db);
ThemeData libraryTheme() => ThemeData(
  brightness: Brightness.dark,
  scaffoldBackgroundColor: const Color(0xff000611),
  colorScheme: const ColorScheme.dark(
    primary: cyan,
    secondary: Color(0xff06b6d4),
    surface: Color(0xff071826),
    error: Color(0xfffecaca),
  ),
  textTheme: const TextTheme(
    headlineLarge: TextStyle(
      fontSize: 32,
      fontWeight: FontWeight.w700,
      color: Colors.white,
    ),
    headlineMedium: TextStyle(
      fontSize: 28,
      fontWeight: FontWeight.w700,
      color: Colors.white,
    ),
    titleLarge: TextStyle(
      fontSize: 22,
      fontWeight: FontWeight.w700,
      color: cyan,
    ),
    titleMedium: TextStyle(
      fontSize: 18,
      fontWeight: FontWeight.w600,
      color: cyan,
    ),
    bodyLarge: TextStyle(fontSize: 16, height: 1.5, color: muted),
    bodyMedium: TextStyle(fontSize: 14, height: 1.4, color: paleCyan),
  ),
  appBarTheme: const AppBarTheme(
    backgroundColor: Colors.black,
    foregroundColor: cyan,
    surfaceTintColor: Colors.transparent,
    elevation: 0,
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: const Color(0xff071826),
    contentPadding: const EdgeInsets.all(14),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(8),
      borderSide: const BorderSide(color: Color(0xff527387)),
    ),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      backgroundColor: cyan,
      foregroundColor: const Color(0xff00121d),
      minimumSize: const Size(48, 48),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      foregroundColor: cyan,
      minimumSize: const Size(48, 48),
      side: const BorderSide(color: Color(0xff06b6d4)),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    ),
  ),
);

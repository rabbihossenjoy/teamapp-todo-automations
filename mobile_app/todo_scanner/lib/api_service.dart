import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class ApiService {
  // Android Emulator: 10.0.2.2
  // iOS Simulator: 127.0.0.1
  // Real Device: Use your Machine's Local IP (e.g. 192.168.1.X)
  static const String baseUrl = 'http://192.168.68.114:8000/api';

  Future<List<dynamic>> getTasks() async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/tasks/'));
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Failed to load tasks: ${response.statusCode}');
      }
    } catch (e) {
      debugPrint("Error fetching tasks: $e");
      // Fallback for iOS/Web if 10.0.2.2 fails?
      // For now, rethrow.
      rethrow;
    }
  }

  Future<void> createTask(String title) async {
    final response = await http.post(
      Uri.parse('$baseUrl/tasks/'),
      headers: {'Content-Type': 'application/json'},
      body: json.encode({'title': title}),
    );
    if (response.statusCode != 201) {
      throw Exception('Failed to create task');
    }
  }

  Future<Map<String, dynamic>> uploadScan(File imageFile) async {
    var request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/tasks/scan_sheet/'),
    );
    request.files.add(
      await http.MultipartFile.fromPath('image', imageFile.path),
    );

    var response = await request.send();
    final respStr = await response.stream.bytesToString();

    if (response.statusCode == 200) {
      return json.decode(respStr);
    } else {
      throw Exception('Failed to upload scan: ${response.statusCode}');
    }
  }

  String getPdfUrl() {
    return '$baseUrl/tasks/download_pdf/';
  }
}

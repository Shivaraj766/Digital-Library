import 'package:supabase_flutter/supabase_flutter.dart';

import '../../../core/config/app_config.dart';

class AuthRepository {
  AuthRepository(this.client);
  final SupabaseClient? client;
  Future<String?> submit(String mode, String email, String password) async {
    final auth = client?.auth;
    if (auth == null) {
      throw const AuthException('Authentication is not configured.');
    }
    switch (mode) {
      case 'login':
        await auth.signInWithPassword(email: email, password: password);
        return null;
      case 'signup':
        await auth.signUp(
          email: email,
          password: password,
          emailRedirectTo: AppConfig.authRedirect,
        );
        return 'Check your email for a confirmation link. If you already have an account, try logging in.';
      case 'forgot-password':
        try {
          await auth.resetPasswordForEmail(
            email,
            redirectTo: AppConfig.authRedirect,
          );
        } catch (_) {
          /* Do not enumerate accounts. */
        }
        return 'If an account exists for that email, a recovery link has been sent. Check your inbox.';
      default:
        await auth.updateUser(UserAttributes(password: password));
        return 'Your password has been updated.';
    }
  }
}

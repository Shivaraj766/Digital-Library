import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/authentication/validation.dart';
import '../../../design_system/theme/library_theme.dart';
import '../../../shared/providers/services.dart';
import '../data/auth_repository.dart';
import '../../../app/router/app_router.dart';

class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key, required this.mode, this.next = '/'});
  final String mode, next;
  @override
  ConsumerState<AuthScreen> createState() => _AuthState();
}

class _AuthState extends ConsumerState<AuthScreen> {
  final form = GlobalKey<FormState>();
  final email = TextEditingController(),
      password = TextEditingController(),
      confirm = TextEditingController();
  bool busy = false, success = false;
  String? notice;
  @override
  void dispose() {
    email.dispose();
    password.dispose();
    confirm.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate() || busy) return;
    if (widget.mode == 'reset-password' && !ref.read(recoveryProvider).active) {
      return;
    }
    setState(() {
      busy = true;
      notice = null;
    });
    try {
      final message = await AuthRepository(ref.read(supabaseProvider))
          .submit(widget.mode, email.text.trim(), password.text);
      if (!mounted) return;
      if (widget.mode == 'login') {
        context.go(safeReturnPath(widget.next));
        return;
      }
      if (widget.mode == 'reset-password') ref.read(recoveryProvider).clear();
      setState(() {
        notice = message;
        success = true;
      });
    } catch (_) {
      if (mounted) {
        setState(
          () => notice =
              'Unable to complete this request. Check your details and try again.',
        );
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final reset = widget.mode == 'reset-password',
        signup = widget.mode == 'signup',
        forgot = widget.mode == 'forgot-password';
    final title = reset
        ? 'Set a new password'
        : signup
        ? 'Create an account'
        : forgot
        ? 'Forgot your password?'
        : 'Welcome back';
    final description = reset
        ? 'Choose a strong new password for your account.'
        : signup
        ? 'Create your Digital Library account to upload and query documents.'
        : forgot
        ? 'Enter your email address and we will send you a password recovery link.'
        : 'Log in to access your study materials.';
    final recovery = ref.watch(recoveryProvider);
    return Scaffold(
      body: DecoratedBox(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            radius: 1.1,
            colors: [Color(0xff001b2b), Color(0xff000611), Colors.black],
            stops: [0, 0.7, 1],
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 448),
                child: Container(
                  padding: const EdgeInsets.all(24),
                  decoration: BoxDecoration(
                    color: const Color(0xf0041222),
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: cyan.withValues(alpha: 0.35)),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.45),
                        blurRadius: 48,
                        offset: const Offset(0, 18),
                      ),
                    ],
                  ),
                  child: ListenableBuilder(
                    listenable: recovery,
                    builder: (context, _) {
                      if (reset && !recovery.active && !success) {
                        return Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Align(
                              alignment: Alignment.centerLeft,
                              child: InkWell(
                                onTap: () => context.go('/'),
                                child: const Text(
                                  'Digital Library',
                                  style: TextStyle(
                                    color: Color(0xff67e8f9),
                                    fontWeight: FontWeight.w700,
                                    fontSize: 16,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: 18),
                            const Text(
                              'Recovery link required',
                              style: TextStyle(
                                fontSize: 24,
                                fontWeight: FontWeight.w700,
                                color: Colors.white,
                              ),
                            ),
                            const SizedBox(height: 12),
                            TextButton(
                              onPressed: () => context.go('/forgot-password'),
                              child: const Text('Request a recovery link'),
                            ),
                          ],
                        );
                      }
                      return Form(
                        key: form,
                        child: AutofillGroup(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Align(
                                alignment: Alignment.centerLeft,
                                child: InkWell(
                                  onTap: () => context.go('/'),
                                  child: const Text(
                                    'Digital Library',
                                    style: TextStyle(
                                      color: Color(0xff67e8f9),
                                      fontWeight: FontWeight.w700,
                                      fontSize: 16,
                                    ),
                                  ),
                                ),
                              ),
                              const SizedBox(height: 18),
                              Text(
                                title,
                                style: const TextStyle(
                                  fontSize: 28,
                                  fontWeight: FontWeight.w700,
                                  color: Colors.white,
                                ),
                              ),
                              const SizedBox(height: 8),
                              Text(
                                description,
                                style: const TextStyle(
                                  color: Color(0xffb6cad7),
                                  height: 1.5,
                                  fontSize: 15,
                                ),
                              ),
                              const SizedBox(height: 20),
                              if (notice != null)
                                Container(
                                  margin: const EdgeInsets.only(bottom: 16),
                                  padding: const EdgeInsets.all(12),
                                  decoration: BoxDecoration(
                                    color: success
                                        ? const Color(0x66064e3b)
                                        : const Color(0x597f1d1d),
                                    borderRadius: BorderRadius.circular(8),
                                  ),
                                  child: Text(
                                    notice!,
                                    semanticsLabel: notice,
                                    style: TextStyle(
                                      color: success
                                          ? const Color(0xffa7f3d0)
                                          : const Color(0xfffecaca),
                                    ),
                                  ),
                                ),
                              if (!success) ...[
                                if (!reset) ...[
                                  const Text(
                                    'Email address',
                                    style: TextStyle(
                                      color: Color(0xffe6f8ff),
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  TextFormField(
                                    controller: email,
                                    keyboardType: TextInputType.emailAddress,
                                    autofillHints: const [AutofillHints.email],
                                    validator: validateEmail,
                                  ),
                                  const SizedBox(height: 16),
                                ],
                                if (!forgot) ...[
                                  Text(
                                    reset ? 'New password' : 'Password',
                                    style: const TextStyle(
                                      color: Color(0xffe6f8ff),
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  TextFormField(
                                    controller: password,
                                    obscureText: true,
                                    autofillHints: [
                                      signup || reset
                                          ? AutofillHints.newPassword
                                          : AutofillHints.password,
                                    ],
                                    validator: (v) => validatePassword(
                                      v,
                                      login: widget.mode == 'login',
                                    ),
                                  ),
                                  const SizedBox(height: 16),
                                ],
                                if (signup || reset) ...[
                                  const Text(
                                    'Confirm password',
                                    style: TextStyle(
                                      color: Color(0xffe6f8ff),
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  TextFormField(
                                    controller: confirm,
                                    obscureText: true,
                                    validator: (v) => v == password.text
                                        ? null
                                        : 'Passwords do not match.',
                                  ),
                                  const SizedBox(height: 16),
                                ],
                                const SizedBox(height: 4),
                                FilledButton(
                                  onPressed: busy ? null : submit,
                                  child: Text(
                                    busy
                                        ? 'Please wait…'
                                        : reset
                                        ? 'Update password'
                                        : signup
                                        ? 'Sign up'
                                        : forgot
                                        ? 'Send recovery link'
                                        : 'Log in',
                                    style: const TextStyle(
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ),
                              ],
                              const SizedBox(height: 16),
                              Wrap(
                                spacing: 16,
                                runSpacing: 8,
                                children: [
                                  if (widget.mode == 'login') ...[
                                    _AuthLink(
                                      label: 'Forgot password?',
                                      onTap: () =>
                                          context.push('/forgot-password'),
                                    ),
                                    _AuthLink(
                                      label: 'Create an account',
                                      onTap: () => context.push(
                                        Uri(
                                          path: '/signup',
                                          queryParameters: {'next': widget.next},
                                        ).toString(),
                                      ),
                                    ),
                                  ] else ...[
                                    _AuthLink(
                                      label: 'Log in',
                                      onTap: () => context.go('/login'),
                                    ),
                                    if (reset)
                                      _AuthLink(
                                        label: 'Request another recovery link',
                                        onTap: () =>
                                            context.go('/forgot-password'),
                                      ),
                                  ],
                                ],
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _AuthLink extends StatelessWidget {
  const _AuthLink({required this.label, required this.onTap});
  final String label;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    child: Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Text(
        label,
        style: const TextStyle(
          color: Color(0xff67e8f9),
          decoration: TextDecoration.underline,
          decorationColor: Color(0xff67e8f9),
        ),
      ),
    ),
  );
}

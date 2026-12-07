/** 演示用本地登录，不访问网络 */
const ROLES: Record<string, { userName: string; email: string }> = {
  Staff: { userName: '小周', email: '客服运营' },
  Admin: { userName: '管理员', email: '平台管理' }
}
export async function fetchLogin(params: Api.Auth.LoginParams): Promise<Api.Auth.LoginResponse> {
  localStorage.setItem('bishe-role', params.userName || 'Staff')
  return { token: 'local', refreshToken: 'local' }
}
export async function fetchGetUserInfo(): Promise<Api.Auth.UserInfo> {
  const u = ROLES[localStorage.getItem('bishe-role') || 'Staff'] || ROLES.Staff
  return { userId: 1, roles: ['R_SUPER'], buttons: [], avatar: '', ...u } as Api.Auth.UserInfo
}

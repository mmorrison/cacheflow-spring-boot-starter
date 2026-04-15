import axios from 'axios'

const KRATOS_URL = import.meta.env.VITE_KRATOS_URL || 'http://localhost:4433'

const auth = axios.create({
  baseURL: KRATOS_URL,
  withCredentials: true,
})

export const AuthService = {
  getWhoAmI: async () => {
    try {
      const response = await auth.get('/sessions/whoami')
      return response.data
    } catch (error) {
      return null
    }
  },

  logout: async () => {
    const response = await auth.get('/self-service/logout/browser')
    window.location.href = response.data.logout_url
  },

  login: () => {
    window.location.href = `${KRATOS_URL}/self-service/login/browser`
  },

  register: () => {
    window.location.href = `${KRATOS_URL}/self-service/registration/browser`
  },
}

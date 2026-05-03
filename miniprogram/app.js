App({
  globalData: {
    userInfo: null,
    token: null,
    baseUrl: 'http://localhost:5000/api'
  },

  onLaunch() {
    const token = wx.getStorageSync('token')
    if (token) {
      this.globalData.token = token
      this.checkLoginStatus()
    }
    
    const userInfo = wx.getStorageSync('userInfo')
    if (userInfo) {
      this.globalData.userInfo = userInfo
    }
  },

  checkLoginStatus() {
    const token = this.globalData.token
    if (!token) return

    wx.request({
      url: `${this.globalData.baseUrl}/auth/check`,
      method: 'GET',
      header: {
        'Authorization': `Bearer ${token}`
      },
      success: (res) => {
        if (res.statusCode !== 200) {
          this.logout()
        }
      },
      fail: () => {
        console.log('网络检查失败')
      }
    })
  },

  login(code) {
    return new Promise((resolve, reject) => {
      wx.request({
        url: `${this.globalData.baseUrl}/auth/login`,
        method: 'POST',
        data: {
          code: code
        },
        success: (res) => {
          if (res.statusCode === 200) {
            const { access_token, user, is_new_user } = res.data
            this.globalData.token = access_token
            this.globalData.userInfo = user
            
            wx.setStorageSync('token', access_token)
            wx.setStorageSync('userInfo', user)
            
            resolve({ user, is_new_user, token: access_token })
          } else {
            reject(res.data?.error || '登录失败')
          }
        },
        fail: (err) => {
          reject(err.errMsg || '网络错误')
        }
      })
    })
  },

  logout() {
    this.globalData.token = null
    this.globalData.userInfo = null
    wx.removeStorageSync('token')
    wx.removeStorageSync('userInfo')
  },

  request(options) {
    const { url, method = 'GET', data = {}, header = {} } = options
    const token = this.globalData.token
    
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }
    
    return new Promise((resolve, reject) => {
      wx.request({
        url: `${this.globalData.baseUrl}${url}`,
        method,
        data,
        header: {
          'Content-Type': 'application/json',
          ...header
        },
        success: (res) => {
          if (res.statusCode === 401) {
            this.logout()
            wx.showToast({
              title: '请先登录',
              icon: 'none'
            })
            reject('未授权')
          } else if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(res.data)
          } else {
            reject(res.data?.error || `请求失败: ${res.statusCode}`)
          }
        },
        fail: (err) => {
          reject(err.errMsg || '网络错误')
        }
      })
    })
  },

  uploadFile(options) {
    const { url, filePath, name = 'image', formData = {} } = options
    const token = this.globalData.token
    
    const header = {}
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }
    
    return new Promise((resolve, reject) => {
      wx.uploadFile({
        url: `${this.globalData.baseUrl}${url}`,
        filePath,
        name,
        formData,
        header,
        success: (res) => {
          if (res.statusCode === 200) {
            try {
              const data = JSON.parse(res.data)
              resolve(data)
            } catch (e) {
              resolve(res.data)
            }
          } else {
            reject(`上传失败: ${res.statusCode}`)
          }
        },
        fail: (err) => {
          reject(err.errMsg || '上传失败')
        }
      })
    })
  }
})

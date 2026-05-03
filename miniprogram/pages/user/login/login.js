const app = getApp()

Page({
  data: {
    loading: false,
    agreementChecked: false
  },

  onLoad(options) {
    const redirect = options.redirect || '/pages/index/index'
    this.setData({ redirect })
  },

  onAgreementChange(e) {
    this.setData({
      agreementChecked: e.detail.value.length > 0
    })
  },

  async onTapLogin() {
    if (!this.data.agreementChecked) {
      wx.showToast({
        title: '请先同意用户协议',
        icon: 'none'
      })
      return
    }

    this.setData({ loading: true })
    wx.showLoading({ title: '登录中...' })

    try {
      const loginRes = await new Promise((resolve, reject) => {
        wx.login({
          success: resolve,
          fail: reject
        })
      })

      if (!loginRes.code) {
        throw new Error('获取登录凭证失败')
      }

      const result = await app.login(loginRes.code)

      wx.hideLoading()
      
      if (result.is_new_user) {
        wx.showModal({
          title: '欢迎加入',
          content: '检测到您是新用户，是否完善个人信息？',
          confirmText: '去完善',
          cancelText: '稍后再说',
          success: (res) => {
            if (res.confirm) {
              wx.redirectTo({
                url: '/pages/user/profile/profile?edit=true'
              })
            } else {
              this.navigateBack()
            }
          }
        })
      } else {
        wx.showToast({
          title: '登录成功',
          icon: 'success'
        })
        setTimeout(() => {
          this.navigateBack()
        }, 1000)
      }

    } catch (e) {
      wx.hideLoading()
      this.setData({ loading: false })
      
      wx.showModal({
        title: '登录失败',
        content: e || '请稍后重试',
        showCancel: false
      })
    }
  },

  navigateBack() {
    const pages = getCurrentPages()
    if (pages.length > 1) {
      wx.navigateBack()
    } else {
      wx.switchTab({
        url: '/pages/index/index'
      })
    }
  },

  onTapBack() {
    this.navigateBack()
  }
})

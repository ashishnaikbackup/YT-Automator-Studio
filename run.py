from studio_app import create_app
app=create_app()
if __name__=='__main__':
    s=app.extensions['studio_settings']; app.run(host='127.0.0.1',port=5050,debug=False,threaded=True)

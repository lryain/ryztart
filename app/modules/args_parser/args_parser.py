import os
import sys
import argparse

from module import Module

class KyssArgsParser(Module):

	def parse(self):
		self.log("Parsing args...")
		# Please add here other args
		parser = argparse.ArgumentParser()
		return parser
